"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : term_extractor.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

LLM Term extraction — names and column display-name assignments only."""

from __future__ import annotations

import json
import logging
import unicodedata
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from semanexus.semantic.deterministic import _is_word_char, to_term_name
from semanexus.semantic.domain import DomainSummary
from semanexus.semantic.language import (
    HAN,
    content_language,
    localized_prompt,
    valid_generated_text,
)
from semanexus.utils.llm_invoke import (
    get_llm_client,
    invoke_with_structured_output,
)
from semanexus.semantic.models import (
    ColumnAttributeSpec,
    ColumnDisplayNamesResult,
    RawTableTermsResult,
    RawTermProposal,
    TableTermsResult,
    TermAttributeAssignment,
    TermColumnRef,
    TermProposal,
)

logger = logging.getLogger(__name__)

_INVALID = {"unnamed", "unknown", "none", ""}
_COLUMN_BATCH_SIZE = 20
# Reasoning models may use part of this budget before producing structured JSON.
_STRUCTURED_MAX_TOKENS = 8192


def _table_reference(table: dict[str, Any]) -> str:
    name = table["name"]
    schema = table.get("schema_name")
    qualified = f"{schema}.{name}" if schema else name
    return f"{qualified} (id={table['id']})" if table.get("id") else qualified


def _is_display_label(label: str) -> bool:
    """Words of letters, digits and marks in any script, single-spaced, each
    starting with a letter, and the first not lowercase.

    For ASCII this is the old ``^[A-Z][A-Za-z0-9]*( [A-Za-z][A-Za-z0-9]*)*$``.
    It also accepts ``Numéro Client`` and ``受注``, which that pattern threw
    away. Scripts without letter case pass the capitalisation rule because
    their letters are never lowercase.
    """
    words = label.split(" ")
    return (
        all(word and word[0].isalpha() for word in words)
        and all(_is_word_char(char) for word in words for char in word)
        and not words[0][0].islower()
    )


_SYSTEM = """\
You propose business Terms for a relational table and assign candidate columns \
to each Term with user-friendly display labels.

Rules:
1. Strongly prefer ONE Term per table. A second Term is warranted ONLY when the \
table is a true junction between two unrelated entities. Never split a single \
entity into separate Terms for its core fields versus its metadata, lifecycle, \
or audit fields — those all belong to the same Term. If in doubt, use one Term.
2. Term names must be user-friendly with spaces between words (e.g. Purchase Order, \
not purchase_orders or PurchaseOrder).
3. Assign EVERY candidate column to exactly one Term. For each assignment return \
source_column exactly as given and a display_name — a user-friendly ColumnAttribute \
label with spaces between words (e.g. Order Date, Total Amount).
4. Do not propose IS_A, PART_OF, or ROLE relationships.
5. If the table name contains a word that indicates it is a variant of another table \
(e.g. ARC, ARCHIVE, HIST, HISTORY, STAGING, DELETED, TEMP), prefix every display_name \
with a qualifying word derived from that suffix \
(e.g. PEOPLE_ARC → "Archived Is Sales Person", ORDERS_HIST → "Historical Total Amount").
6. Describe the table's grain and purpose in table_description. In synonyms retain \
aliases explicitly given in the description and, when supported, one concise \
Simplified Chinese name for the Term. Never invent an acronym or alias.
For each description, use only the supplied comments and columns. If evidence describes
the grain alone, report the grain alone. Do not assume customers, downstream uses,
or a purchasing process from a generic table or field name.
Keep all physical identifiers and annotation field names exactly as given."""


_SYSTEM_ZH = """\
你负责把关系表编译为业务术语，并为候选列拟定简体中文的业务显示名称。
1. 每张表优先生成一个术语。只有表确实是两个不同实体的关联表，才可提出第二个术语。\
同一实体的基础字段、元数据、生命周期和审计字段归入同一个术语。
2. 术语、表说明、字段显示名和描述使用简体中文，优先采用输入中有依据的中文业务用语。\
保留输入中明确给出的 ETL、UUID 等缩写和业务单位；没有给出单位时不得补充单位。
3. 每个候选列恰好分配一次。source_column 是物理列名，必须原样返回。\
物理表名、列名、数据类型、枚举值和结构化输出的键保持原样。
4. 不提议 IS_A、PART_OF 或 ROLE 关系。
5. 归档、历史、暂存等变体表的字段显示名应体现限定含义，例如「历史订单金额」。
6. table_description 用一句话说明表的业务目的和每行代表什么。synonyms 仅收录输入中已有的\
别名、缩写，以及有充足依据时的一个对应英文名，例如「ETL 导入文件」的 ETL Import File。\
不得凭空补充业务含义、单位、计算口径或枚举映射；例如输入只有客户订单时，\
不要推断是采购订单、商品或服务，也不要推断由谁发起。证据不足时只使用中性名称「订单」，\
业务定义只陈述输入能支持的内容。术语 description 和 table_description 都要遵守此要求。例如资料只写「每行代表一笔订单」时，术语定义可写「每条记录对应一笔订单」，不要补写发起人、采购、付款或履约过程。"""


def _normalize_label(name: str, *, fallback: str) -> str:
    cleaned = unicodedata.normalize("NFC", name.strip())
    if "-" in cleaned and cleaned.isupper() and cleaned.replace("-", "").isalnum():
        return cleaned
    if HAN.search(cleaned):
        if all(_is_word_char(char) or char in " ()（）/／-·%％" for char in cleaned):
            return cleaned
        return fallback
    if cleaned.lower() in _INVALID or not _is_display_label(cleaned):
        return fallback
    return to_term_name(cleaned)


def _generated_label(label: str) -> str:
    cleaned = _normalize_label(label, fallback="")
    return cleaned if valid_generated_text(cleaned) else ""


def _format_spec_line(spec: ColumnAttributeSpec) -> str:
    desc = f" — {spec.column_description}" if spec.column_description else ""
    return f"  - source_column={spec.source_column} ({spec.datatype}){desc}"


def apply_display_names_to_specs(
    table_result: TableTermsResult,
    specs: list[ColumnAttributeSpec],
) -> None:
    """Write LLM display labels back onto column specs for downstream merges."""
    by_column = {spec.source_column: spec for spec in specs}
    for term in table_result.terms:
        for attr in term.attributes:
            spec = by_column.get(attr.source_column)
            if spec is not None:
                spec.display_name = attr.display_name
    for spec in specs:
        if not spec.display_name:
            spec.display_name = spec.name


def _fallback_result(
    table: dict[str, Any],
    specs: list[ColumnAttributeSpec],
    reason: str,
) -> TableTermsResult:
    """One Term named after the table, holding every candidate column.

    A placeholder, not meaning: the result carries *reason* so the Term is
    stored as a fallback rather than passed off as the model's proposal.
    """
    logger.warning(
        "Term extraction for table %s fell back to a placeholder Term: %s",
        _table_reference(table),
        reason,
    )
    name = to_term_name(table["name"])
    attributes = [
        TermAttributeAssignment(
            source_column=spec.source_column,
            display_name=spec.name,
        )
        for spec in specs
    ]
    result = TableTermsResult(
        terms=[
            TermProposal(
                name=name,
                description=localized_prompt(
                    f"Business entity represented by table {table['name']}",
                    f"由表 {table['name']} 表示的业务实体，含义待补充。",
                ),
                attributes=attributes,
            )
        ],
        fallback_reason=reason,
    )
    apply_display_names_to_specs(result, specs)
    return result


def _sanitize_result(
    result: RawTableTermsResult,
    *,
    table: dict[str, Any],
    specs: list[ColumnAttributeSpec],
) -> TableTermsResult:
    spec_by_column = {spec.source_column: spec for spec in specs}
    allowed_columns = set(spec_by_column)
    default_term = to_term_name(table["name"])

    sanitized_terms: list[TermProposal] = []
    seen_term_names: set[str] = set()
    assigned_columns: set[str] = set()

    for raw_term in result.terms:
        term_name = _generated_label(raw_term.name)
        if not term_name:
            if content_language() == "zh-CN":
                continue
            term_name = default_term
        if term_name in seen_term_names:
            continue
        seen_term_names.add(term_name)

        attributes: list[TermAttributeAssignment] = []
        for raw_attr in raw_term.attributes:
            source_column = raw_attr.source_column
            if (
                not source_column
                or source_column not in allowed_columns
                or source_column in assigned_columns
            ):
                continue
            spec = spec_by_column[source_column]
            attributes.append(
                TermAttributeAssignment(
                    source_column=source_column,
                    display_name=_generated_label(raw_attr.display_name) or spec.name,
                )
            )
            assigned_columns.add(source_column)

        description = raw_term.description.strip()
        sanitized_terms.append(
            TermProposal(
                name=term_name,
                description=description
                if valid_generated_text(description, description=True)
                else "",
                synonyms=list(
                    dict.fromkeys(
                        value
                        for alias in raw_term.synonyms
                        if (value := alias.strip())
                        and value.casefold() != term_name.casefold()
                    )
                ),
                attributes=attributes,
            )
        )

    if not sanitized_terms:
        return _fallback_result(table, specs, "no proposed Term survived validation")

    # Any unassigned columns fall back to the first Term.
    primary = sanitized_terms[0]
    for spec in specs:
        if spec.source_column not in assigned_columns:
            primary.attributes.append(
                TermAttributeAssignment(
                    source_column=spec.source_column,
                    display_name=spec.name,
                )
            )
            assigned_columns.add(spec.source_column)

    table_text = result.table_description.strip()
    table_result = TableTermsResult(
        terms=sanitized_terms,
        table_description=table_text
        if valid_generated_text(table_text, description=True)
        else "",
    )
    apply_display_names_to_specs(table_result, specs)
    return table_result


def _column_reference(value: str, allowed: set[str]) -> str:
    """Accept a copied prompt prefix only when it resolves to an exact column.

    A physical column can itself start with this prefix, so exact names win.
    Unknown or ambiguous references remain unchanged for normal validation.
    """
    if value in allowed:
        return value
    prefix = "source_column="
    if value.startswith(prefix) and value[len(prefix) :] in allowed:
        return value[len(prefix) :]
    return value


def _normalize_term_column_references(
    result: RawTableTermsResult, specs: list[ColumnAttributeSpec]
) -> None:
    allowed = {spec.source_column for spec in specs}
    for term in result.terms:
        term.group_columns = [
            _column_reference(name, allowed) for name in term.group_columns
        ]
        for attribute in term.attributes:
            attribute.source_column = _column_reference(
                attribute.source_column, allowed
            )


def generate_column_display_names(
    table_name: str,
    term_name: str,
    specs: list[ColumnAttributeSpec],
    *,
    attempts: int = 1,
) -> dict[str, str]:
    """Name a selected set of columns without changing which Term owns them."""
    system = localized_prompt(
        "Use the table, Term and column information to name each attribute in English. "
        "Use readable labels like Order Date. Return physical source_column exactly as given.",
        "根据表、术语和字段信息为每个字段生成简体中文业务显示名，例如「订单日期」。"
        "保留单位及 ETL 等技术缩写，source_column 必须逐字复制，切勿编造业务含义。",
    )
    names: dict[str, str] = {}
    for start in range(0, len(specs), _COLUMN_BATCH_SIZE):
        pending = {
            spec.source_column: spec
            for spec in specs[start : start + _COLUMN_BATCH_SIZE]
        }
        allowed = set(pending)
        for _ in range(attempts):
            if not pending:
                break
            evidence = "\n".join(_format_spec_line(spec) for spec in pending.values())
            result = invoke_with_structured_output(
                get_llm_client(temperature=0.0, max_tokens=_STRUCTURED_MAX_TOKENS),
                [
                    SystemMessage(content=system),
                    HumanMessage(
                        content=f"Table: {table_name}\nTerm: {term_name}\n{evidence}"
                    ),
                ],
                ColumnDisplayNamesResult,
            )
            if result:
                for attribute in result.attributes:
                    column = _column_reference(attribute.source_column, allowed)
                    if column in pending and (
                        name := _generated_label(attribute.display_name)
                    ):
                        names[column] = name
                        del pending[column]
    return names


def _complete_assignments(
    table_name: str,
    result: RawTableTermsResult,
    specs: list[ColumnAttributeSpec],
    *,
    wide: bool,
) -> list[str]:
    """Complete labels in bounded batches after the table-level Term decision."""
    by_column = {spec.source_column: spec for spec in specs}
    secondary = {column for term in result.terms[1:] for column in term.group_columns}
    groups: list[dict[str, str]] = []
    assigned: set[str] = set()
    for index, term in enumerate(result.terms):
        proposed = {attr.source_column: attr.display_name for attr in term.attributes}
        columns = proposed.keys()
        if wide:
            columns = set(term.group_columns) if index else by_column.keys() - secondary
        group = {
            column: proposed.get(column, "")
            for column in by_column
            if column in columns and column not in assigned
        }
        groups.append(group)
        assigned.update(group)
    groups[0].update(
        dict.fromkeys((key for key in by_column if key not in assigned), "")
    )
    missing: list[str] = []
    for term, group in zip(result.terms, groups, strict=True):
        pending = [
            by_column[key]
            for key, value in group.items()
            if not _generated_label(value)
        ]
        generated = generate_column_display_names(
            table_name, term.name, pending, attempts=2 if wide else 1
        )
        missing.extend(
            spec.source_column
            for spec in pending
            if spec.source_column not in generated
        )
        group.update(generated)
        term.attributes = [
            TermColumnRef(source_column=key, display_name=value)
            for key, value in group.items()
        ]
    if missing:
        logger.warning(
            "Term extraction for %s used source labels for %d/%d columns: %s",
            table_name,
            len(missing),
            len(specs),
            missing,
        )
    return missing


def _proposal_errors(
    result: RawTableTermsResult, specs: list[ColumnAttributeSpec], *, wide: bool
) -> list[str]:
    """Reject ambiguous groups instead of silently moving columns to another Term."""
    allowed = {spec.source_column for spec in specs}
    names: set[str] = set()
    errors: list[str] = []
    owners: dict[str, str] = {}
    for index, term in enumerate(result.terms):
        name = _generated_label(term.name)
        if not name:
            errors.append(f"invalid term name {term.name!r}")
        elif name.casefold() in names:
            errors.append(f"duplicate term name {name!r}")
        else:
            names.add(name.casefold())
        labels: dict[str, str] = {}
        for attr in term.attributes:
            if (
                attr.source_column in labels
                and labels[attr.source_column] != attr.display_name
            ):
                errors.append(
                    f"conflicting labels for source column {attr.source_column!r} in term {term.name!r}"
                )
            labels[attr.source_column] = attr.display_name
        columns = (
            term.group_columns if wide else [a.source_column for a in term.attributes]
        )
        if index and not columns:
            errors.append(f"secondary term {term.name!r} has no source columns")
        for column in columns:
            if column not in allowed:
                errors.append(f"unknown source column {column!r} in term {term.name!r}")
            elif column in owners and owners[column] != str(index):
                errors.append(f"source column {column!r} assigned to multiple terms")
            else:
                owners[column] = str(index)
        # An unexpected physical name is evidence of an invalid model response,
        # including a wide-table response whose attributes would otherwise be ignored.
        other_columns = (
            [a.source_column for a in term.attributes] if wide else term.group_columns
        )
        for column in other_columns:
            if column not in allowed:
                errors.append(f"unknown source column {column!r} in term {term.name!r}")
    if not wide and len(result.terms) > 1:
        unassigned = sorted(allowed - owners.keys())
        if unassigned:
            errors.append(
                f"unassigned source columns {unassigned!r} across multiple terms"
            )
    if wide:
        for index, term in enumerate(result.terms):
            for attr in term.attributes:
                owner = owners.get(attr.source_column, "0")
                if attr.source_column in allowed and owner != str(index):
                    errors.append(
                        f"conflicting group and attribute owner for source column {attr.source_column!r}"
                    )
    return list(dict.fromkeys(errors))


def _complete_descriptions(
    client: Any,
    result: RawTableTermsResult,
    *,
    table: dict[str, Any],
    prompt: str,
    generate_table_description: bool,
) -> list[str]:
    """Retry only missing descriptions and keep original names and assignments."""
    source_description = (table.get("description") or "").strip()
    needs_table = generate_table_description and (
        not source_description
        or source_description.casefold() == table["name"].casefold()
    )
    pending_table = needs_table and not valid_generated_text(
        result.table_description.strip(), description=True
    )
    pending_terms = {
        _generated_label(term.name): term
        for term in result.terms
        if not valid_generated_text(term.description.strip(), description=True)
    }
    if pending_table or pending_terms:
        instruction = localized_prompt(
            "Only complete the requested descriptions in English. Return the exact "
            "existing term names. Do not change names, column assignments or SQL.",
            "只补全所请求的简体中文描述；术语名称必须逐字返回已有名称，"
            "不要修改术语名称、字段归属或 SQL。不得编造业务含义。",
        )
        fields = {"table_description": pending_table, "terms": list(pending_terms)}
        correction = invoke_with_structured_output(
            client,
            [
                SystemMessage(content=instruction),
                HumanMessage(
                    content=f"{prompt}\n\nRequested fields: {json.dumps(fields, ensure_ascii=False)}"
                ),
            ],
            RawTableTermsResult,
        )
        if correction:
            if pending_table and valid_generated_text(
                correction.table_description.strip(), description=True
            ):
                result.table_description = correction.table_description
                pending_table = False
            corrected_terms: dict[str, RawTermProposal] = {}
            ambiguous: set[str] = set()
            for proposed in correction.terms:
                name = _generated_label(proposed.name)
                if name in corrected_terms:
                    ambiguous.add(name)
                corrected_terms[name] = proposed
            for name, proposed in corrected_terms.items():
                if (
                    name in pending_terms
                    and name not in ambiguous
                    and valid_generated_text(
                        proposed.description.strip(), description=True
                    )
                ):
                    pending_terms.pop(name).description = proposed.description
    failures = ["table.description"] if pending_table else []
    failures.extend(f"term[{name}].description" for name in pending_terms)
    return failures


def extract_term(
    table: dict[str, Any],
    ctx: dict[str, Any],
    specs: list[ColumnAttributeSpec],
    *,
    domain_summary: DomainSummary | None = None,
    generate_table_description: bool = True,
) -> TableTermsResult:
    """Propose one or more Terms and assign candidate column attributes to each."""
    if not specs:
        return _fallback_result(table, specs, "no candidate columns")

    description = table.get("description") or ""

    wide = len(specs) > _COLUMN_BATCH_SIZE
    spec_lines = "\n".join(_format_spec_line(spec)[:320] for spec in specs)
    domain_block = ""
    if domain_summary:
        domain_block = (
            f"\nDomains: {', '.join(domain_summary.domains[:8])}\n"
            f"Core entities: {', '.join(domain_summary.core_entities[:12])}\n"
        )
    prompt = (
        f"Table: {table['name']}\n"
        f"Description: {description}\n"
        f"Candidate columns:\n"
        f"{spec_lines}\n"
        f"{domain_block}"
        + localized_prompt(
            "\nUse the table and column evidence above for every claim in both descriptions.",
            "\n术语描述和表描述的每项业务事实，都应能在上面的表说明或字段中找到依据。",
        )
    )
    system = localized_prompt(_SYSTEM, _SYSTEM_ZH)
    if wide:
        system += localized_prompt(
            "\nFor this wide table do the table-level task only. Return no attributes. "
            "Put exact column names for secondary Terms in group_columns. The first Term owns every other column.",
            "\n宽表只做表级判断，attributes 留空。只有第二个术语时，在 group_columns 写该术语的物理列名，"
            "其他列全部归首个术语。字段显示名会在后续按批生成。",
        )
    else:
        system += localized_prompt(
            "\nThis table is not wide. Set group_columns to [] for every Term and "
            "assign physical columns only in attributes.",
            "\n本表是普通表。每个术语的 group_columns 必须是空数组 []。"
            "只在 attributes 中填写输入给出的物理列名。",
        )
    messages = [SystemMessage(content=system), HumanMessage(content=prompt)]
    client = get_llm_client(temperature=0.0, max_tokens=_STRUCTURED_MAX_TOKENS)
    result = invoke_with_structured_output(client, messages, RawTableTermsResult)
    if result:
        _normalize_term_column_references(result, specs)
    errors = (
        _proposal_errors(result, specs, wide=wide) if result and result.terms else []
    )
    if not result or not result.terms or errors:
        if errors:
            logger.warning(
                "Invalid term grouping for table %s; retrying: %s",
                _table_reference(table),
                errors,
            )
        retry_messages = messages
        if errors:
            allowed = ", ".join(spec.source_column for spec in specs)
            correction = localized_prompt(
                f"\nThe previous proposal was invalid: {'; '.join(errors)}. "
                f"Use only these exact physical column names: {allowed}.",
                f"\n之前的列分配无效：{'；'.join(errors)}。"
                f"只能使用以下物理列名，逐字照写：{allowed}。",
            )
            retry_messages = [messages[0], HumanMessage(content=prompt + correction)]
        retry = invoke_with_structured_output(
            client, retry_messages, RawTableTermsResult
        )
        if retry and retry.terms:
            _normalize_term_column_references(retry, specs)
            result = retry
    if result is None:
        return _fallback_result(table, specs, "the model returned no structured result")
    if not result.terms:
        return _fallback_result(table, specs, "no proposed Term survived validation")
    errors = _proposal_errors(result, specs, wide=wide)
    if errors:
        raise ValueError(
            f"Term grouping for table {_table_reference(table)!r} remains invalid: {'; '.join(errors)}"
        )
    failures = _complete_descriptions(
        client,
        result,
        table=table,
        prompt=prompt,
        generate_table_description=generate_table_description,
    )
    missing_columns = _complete_assignments(table["name"], result, specs, wide=wide)
    failures.extend(f"column[{name}].display_name" for name in missing_columns)
    sanitized = _sanitize_result(result, table=table, specs=specs)
    if failures:
        sanitized.fallback_reason = f"Table {_table_reference(table)}: incomplete generated fields: {', '.join(failures)}"
        logger.warning("%s", sanitized.fallback_reason)
    return sanitized
