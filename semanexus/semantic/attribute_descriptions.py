"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : attribute_descriptions.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Describe every ColumnAttribute once the rest of the semantic layer exists.

The table pass writes attributes without a description: what an attribute
means depends on what it is linked to, and the links — semantic FKs, term
families — are only known after every table was visited. This last stage
writes one sentence per undescribed attribute from its Term, table and column,
its type, samples and format, the FKs at either end of it, and its family.

The Column keeps its own short description, and the attribute's embedding is
built from that, so nothing is re-embedded here.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from typing import Any

from semanexus.dal.attributes import (
    fetch_attributes_to_describe,
    fetch_semantic_fk_ends,
    store_attribute_descriptions,
)
from semanexus.semantic.cancellation import is_cancelled
from semanexus.semantic.date_format import is_date_type
from semanexus.semantic.deterministic import describe_columns, repetition_note
from semanexus.semantic.language import localized_prompt
from semanexus.semantic.value_notes import EVIDENCE_RULES, prompt_note
from semanexus.utils.sample_values import (
    parse_sample_values,
    stringify_sample_values,
)

logger = logging.getLogger(__name__)

_BATCH_SIZE = 15
_MAX_WORKERS = 4
_MAX_SAMPLES = 5
_MAX_SAMPLE_LEN = 30
_MAX_FINITE_VALUES = 25
_MAX_SAMPLE_CHARS = _MAX_SAMPLES * _MAX_SAMPLE_LEN
_MAX_REFERRERS = 5

_SYSTEM = (
    """\
You are writing the business glossary of a semantic layer. For every column \
you are given, write ONE sentence of at most 30 words saying what the \
attribute means in business terms.

Use all the evidence given: the Term and table the attribute belongs to, the \
column's own description, its data type, sample values, value format and \
notes, the columns it references or that reference it, and the table family.

Rules:
- Write a new sentence; never copy the column, table or Term description.
- State a reference as a business relationship ("identifies the customer who \
placed the order"), not as a table and column name.
- When a value format is given, state it.
- Use only facts supported by the evidence. A date type gives a format, not the
business event that happened that day. An amount does not imply a currency,
a default unit or any financial reporting purpose.
- Never infer uniqueness from an identifier name or a subset of a composite key.
"""
    + EVIDENCE_RULES
    + """
- Return exactly one entry per column, using the physical column name."""
)

_SYSTEM_ZH = """\
为业务词汇表里的每个列属性写一句简体中文描述。结合术语、所属表、物理列描述、\
数据类型、格式和已给出的关系来说明业务含义。用业务用语解释引用关系，\
关系的业务角色、时间含义、单位和业务用途，都必须有明确证据才可以写。\
「订单金额」在没有单位证据时只写「该笔订单记录的金额」，不补币种、本位币、销售或财务用途。\
「订单日期」若未说明事件，只写「该笔订单记录的日期」，不推测客户提交或创建时间。\
分类编码只说明它记录的类别，不推断分类业务或用途。\
不要从编号、样例或复合键中的单列推断唯一性。每条描述至少包含三个汉字，用完整短句，不能只给字段译名。\
如有引用，说明被引用对象在本行所起的作用。样例中的代码对应和疑似缺失标记只作线索，不能据此断定完整映射或缺失含义。每列恰好返回一条，结构化输出中的物理列名原样返回。"""


def describe_column_attributes(database_name: str) -> int:
    """Write a description onto every undescribed attribute of *database_name*.

    Returns the number of attributes written.
    """
    rows = fetch_attributes_to_describe(database_name)
    if not rows:
        logger.info("describe_column_attributes: every attribute is described")
        return 0

    references: dict[str, list[str]] = defaultdict(list)
    referrers: dict[str, list[str]] = defaultdict(list)
    for end in fetch_semantic_fk_ends(database_name):
        references[end["source_column_id"]].append(
            f"{end['target_table_name']}.{end['target_column_name']}"
        )
        referrers[end["target_attribute_id"]].append(
            f"{end['source_table_name']}.{end['source_column_name']}"
        )

    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[(row["table_id"], row["term_name"])].append(row)
    batches = [
        group[i : i + _BATCH_SIZE]
        for group in groups.values()
        for i in range(0, len(group), _BATCH_SIZE)
    ]

    def describe(batch: list[dict[str, Any]]) -> int:
        if is_cancelled():
            return 0
        try:
            return _describe_batch(batch, references, referrers)
        except Exception:
            logger.exception(
                "describe_column_attributes: failed for table %s",
                batch[0]["table_name"],
            )
            return 0

    with ThreadPoolExecutor(max_workers=min(_MAX_WORKERS, len(batches))) as pool:
        futures = [
            pool.submit(copy_context().run, describe, batch) for batch in batches
        ]
        written = sum(future.result() for future in futures)
    if is_cancelled():
        logger.info("describe_column_attributes: cancelled")
    return written


def _describe_batch(
    batch: list[dict[str, Any]],
    references: dict[str, list[str]],
    referrers: dict[str, list[str]],
) -> int:
    return sum(
        _describe_round(rows, references, referrers)
        for rows in _rounds(batch, referrers)
    )


def _rounds(
    batch: list[dict[str, Any]], referrers: dict[str, list[str]]
) -> list[list[dict[str, Any]]]:
    """Split a batch so each request names a physical column at most once.

    Several attributes can share one physical column (after a model import).
    A reply carries one description per column name, so attributes on one
    column are asked about together only when they have the same relationship
    evidence; otherwise the text could describe one attribute's relationships
    and be stored on another. Without shared columns this is a single round.
    """
    groups: dict[str, dict[tuple[str, ...], list[dict[str, Any]]]] = {}
    for row in batch:
        evidence = tuple(referrers.get(row["attribute_id"], []))
        groups.setdefault(row["column_name"], {}).setdefault(evidence, []).append(row)
    rounds: list[list[dict[str, Any]]] = []
    for by_evidence in groups.values():
        for i, rows in enumerate(by_evidence.values()):
            if i == len(rounds):
                rounds.append([])
            rounds[i].extend(rows)
    return rounds


def _describe_round(
    batch: list[dict[str, Any]],
    references: dict[str, list[str]],
    referrers: dict[str, list[str]],
) -> int:
    """Describe the columns of one round; attributes on a column share the text."""
    by_column: dict[str, list[dict[str, Any]]] = {}
    for row in batch:
        by_column.setdefault(row["column_name"], []).append(row)

    def prompt_for(names: set[str]) -> str | None:
        if is_cancelled():
            return None
        return _prompt(
            [rows[0] for name, rows in by_column.items() if name in names],
            references,
            referrers,
        )

    generated = describe_columns(
        localized_prompt(_SYSTEM, _SYSTEM_ZH),
        _prompt([rows[0] for rows in by_column.values()], references, referrers),
        {
            name: rows[0].get("data_type") or "unknown"
            for name, rows in by_column.items()
        },
        reask_prompt=prompt_for,
    )
    missing = [name for name in by_column if name not in generated]
    if missing:
        logger.warning(
            "Table %s (%s), term %r has attributes without descriptions: %s",
            batch[0]["table_name"],
            batch[0]["table_id"],
            batch[0]["term_name"],
            missing,
        )
    descriptions = {}
    contexts = {}
    for name, text in generated.items():
        for row in by_column[name]:
            aid = row["attribute_id"]
            descriptions[aid] = text
            contexts[aid] = row["draft_context"]
    return store_attribute_descriptions(descriptions, contexts=contexts)


def _prompt(
    batch: list[dict[str, Any]],
    references: dict[str, list[str]],
    referrers: dict[str, list[str]],
) -> str:
    first = batch[0]
    term_description = _text(first.get("term_description"))
    table_description = _text(first.get("table_description"))
    lines = [f"Term: {first['term_name']}" + _dash(term_description)]
    lines.append(
        f"Table: {first['table_name']}"
        + _dash(_distinct(table_description, term_description))
    )
    if first.get("family_prefix"):
        lines.append(
            f"Family: {first['family_prefix']} — the table is one copy of a set "
            "of tables repeated under several prefixes"
        )
    lines.append("Columns:")
    for row in batch:
        lines.append(
            _column_line(
                row,
                references.get(row["column_id"], []),
                referrers.get(row["attribute_id"], []),
                (term_description, table_description),
            )
        )
    return "\n".join(lines)


def _column_line(
    row: dict[str, Any],
    references: list[str],
    referrers: list[str],
    seen: tuple[str, str],
) -> str:
    name = row["column_name"]
    facts: list[str] = []
    if note := repetition_note(row.get("distinct_ratio")):
        facts.append(note)
    description = _distinct(_text(row.get("column_description")), name, *seen)
    if description:
        facts.append(f"description: {description}")
    if not is_date_type(row.get("data_type")):
        samples = _samples(row)
        if samples:
            facts.append(f"samples: {', '.join(samples)}")
    if row.get("format"):
        facts.append(f"format: {row['format']}")
    if row.get("value_notes"):
        facts.append(f"notes: {prompt_note(row['value_notes'])}")
    if references:
        facts.append(f"references: {', '.join(sorted(references))}")
    if referrers:
        shown = sorted(referrers)[:_MAX_REFERRERS]
        more = len(referrers) - len(shown)
        facts.append(
            f"referenced by: {', '.join(shown)}" + (f" and {more} more" if more else "")
        )
    line = f"  - {name} ({row.get('data_type') or 'unknown'})"
    return f"{line} — {'; '.join(facts)}" if facts else line


def _samples(row: dict[str, Any]) -> list[str]:
    """Keep short complete sets only when they fit the old sample text budget.

    Completeness alone does not make long strings safe prompt evidence. Never
    relax the per-value limit, and leave incomplete/oversized profiles on the
    existing five-sample path. No warehouse reads or stored-value changes.
    """
    raw = row.get("sample_values")
    if row.get("sample_values_complete") is True:
        values = parse_sample_values(raw)
        if (
            values
            and len(values) <= _MAX_FINITE_VALUES
            and all(isinstance(value, str) for value in values)
            and all(len(value) <= _MAX_SAMPLE_LEN for value in values)
            and len(", ".join(values)) <= _MAX_SAMPLE_CHARS
        ):
            return values
    return (stringify_sample_values(raw, max_len=_MAX_SAMPLE_LEN) or [])[:_MAX_SAMPLES]


def _text(value: Any) -> str:
    return (value or "").strip()


def _distinct(text: str, *others: str) -> str:
    """*text*, or ``""`` when it only repeats one of *others* (case-insensitively)."""
    folded = text.casefold()
    return "" if any(folded == other.casefold() for other in others) else text


def _dash(text: str) -> str:
    return f" — {text}" if text else ""
