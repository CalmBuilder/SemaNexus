"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : deterministic.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Deterministic column mapping — exclude FK columns."""

from __future__ import annotations

import logging
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextvars import copy_context
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from semanexus.dal.datasources import (
    store_column_descriptions,
    store_missing_table_description,
)
from semanexus.semantic.date_format import is_date_type
from semanexus.semantic.language import localized_prompt, valid_generated_text
from semanexus.semantic.models import ColumnAttributeSpec, ColumnDescriptionResult
from semanexus.utils.catalog_reembed import refresh_catalog_embeddings
from semanexus.utils.llm_invoke import (
    get_llm_client,
    invoke_with_structured_output,
)

logger = logging.getLogger(__name__)

# Wide tables make the model emit one JSON object per column in a single
# structured-output response; large batches generate too many tokens and time
# out. Bucket columns into small batches and describe them concurrently so one
# slow/failed batch never wipes out the whole table's descriptions.
_DESCRIPTION_BATCH_SIZE = 15
_DESCRIPTION_MAX_WORKERS = 1

_DESCRIPTION_SYSTEM = """\
You are a data analyst documenting the columns of a relational table for a \
semantic layer. For every column you are given, write ONE concise sentence \
describing what the column represents in business terms.

Rules:
- Use the column name, data type, and sample values as evidence.
- Keep each description to a single, factual sentence — no speculation.
- Never infer currency, units, precision, identifier formats, dates, or business rules \
  unless they are explicitly present in the input. Omit unknown details.
- Return exactly one entry per column provided, using the physical column name."""

_DESCRIPTION_SYSTEM_ZH = """\
为语义层中的每个字段写一句简体中文的业务描述。依据字段名、类型及给出的样例，\
只说明能确认的含义，保留业务单位、技术缩写以及给出的数据格式。\
没有明确提供的信息一律省略：不得猜测币种、金额单位、小数位数、编号格式、日期含义或业务规则，\
也不要编造样例。字段名是 order_amount 时只能说明订单金额，不能推断人民币或元。\
每列恰好返回一条，结构化输出中的物理列名原样返回。"""


def _is_word_char(char: str) -> bool:
    """Letters, digits and combining marks in any script.

    Marks count so that Devanagari vowel signs or a decomposed accent stay
    inside their word; Python's ``\\w`` leaves them out.
    """
    return char.isalnum() or unicodedata.category(char).startswith("M")


def _words(text: str) -> list[str]:
    words: list[str] = []
    current: list[str] = []
    for char in text:
        if _is_word_char(char):
            current.append(char)
        elif current:
            words.append("".join(current))
            current = []
    if current:
        words.append("".join(current))
    return words


def to_term_name(table_name: str) -> str:
    """Return a human-readable fallback Term name from a physical table name.

    Words in any script are kept: ``고객`` stays ``고객`` and ``Société_Générale``
    becomes ``Société Générale``. An ASCII-only split used to turn non-Latin
    names into ``""``, a Term that is never embedded and so never retrieved.
    If nothing word-like remains, the stripped table name itself is returned,
    never an empty name.
    """
    stripped = unicodedata.normalize("NFC", table_name.strip())
    separated = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", stripped)
    separated = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", separated)
    name = " ".join(
        part if part.isupper() else part.capitalize() for part in _words(separated)
    )
    return name or stripped


def fk_source_columns(fks: list[dict[str, Any]]) -> set[str]:
    return {fk["source_column"] for fk in fks if fk.get("source_column")}


def _get_column_samples(
    col: dict[str, Any],
    columns_profiling_samples: dict[str, dict[str, Any]],
) -> list[str]:
    """Profiled sample values for a column.

    Date/time columns are excluded — concrete dates add no business meaning
    (to an LLM description prompt, or as a stand-in when no description
    needed to be generated).
    """
    if is_date_type(col.get("data_type")):
        return []
    name = col.get("name", "")
    samples = (columns_profiling_samples.get(name) or {}).get("sample_values") or []
    return [str(s) for s in samples]


def _describe_column_batch(
    columns: list[dict[str, Any]],
    columns_profiling_samples: dict[str, dict[str, Any]],
) -> dict[str, str]:
    """Ask the LLM for a business description of a single batch of columns.

    Returns a ``{column_name: description}`` map; empty when the call fails.
    """
    lines = []
    for col in columns:
        name = col.get("name", "")
        data_type = col.get("data_type") or "unknown"
        line = f"  - {name} ({data_type})"
        if samples := _get_column_samples(col, columns_profiling_samples):
            line += f" — samples: {', '.join(samples)}"
        lines.append(line)

    return describe_columns(
        localized_prompt(_DESCRIPTION_SYSTEM, _DESCRIPTION_SYSTEM_ZH),
        "Columns:\n" + "\n".join(lines),
        [c.get("name", "") for c in columns if c.get("name")],
    )


def describe_columns(
    system_prompt: str,
    prompt: str,
    requested_names: list[str],
) -> dict[str, str]:
    """Describe the requested columns and retry any missing or invalid fields once."""
    pending = dict.fromkeys(requested_names)
    if not pending:
        return {}
    try:
        client = get_llm_client(temperature=0.0)
    except Exception:
        logger.warning(
            "column description batch errored — proceeding without them",
            exc_info=True,
        )
        return {}
    out: dict[str, str] = {}
    for attempt in range(2):
        if not pending:
            break
        request = prompt
        if attempt:
            retry = localized_prompt(
                "Return descriptions only for these physical column names: ",
                "仅返回以下物理列的描述：",
            )
            request = (
                f"{prompt}\n\n{retry}{json.dumps(list(pending), ensure_ascii=False)}"
            )
        try:
            result = invoke_with_structured_output(
                client,
                [SystemMessage(content=system_prompt), HumanMessage(content=request)],
                ColumnDescriptionResult,
            )
        except Exception:
            logger.warning("Column description request failed", exc_info=True)
            continue
        if not result:
            continue
        for item in result.descriptions:
            name = item.column_name
            description = item.description.strip()
            if not valid_generated_text(description, description=True):
                continue
            if name not in pending:
                # Some models repeat the prompt's “column_name (TYPE)” annotation.
                prefixes = [key for key in pending if name.startswith(key + " (")]
                name = max(prefixes, key=len, default="")
            if name in pending:
                out[name] = description
                del pending[name]
    if pending:
        logger.warning(
            "Descriptions unavailable for %d/%d columns",
            len(pending),
            len(requested_names),
        )
    return out


def _generate_column_descriptions(
    columns: list[dict[str, Any]],
    columns_profiling_samples: dict[str, dict[str, Any]] | None,
) -> dict[str, str]:
    """Ask the LLM for a business description of each column.

    Columns are bucketed into small batches described concurrently, so wide
    tables don't overflow a single structured-output response (which times out).

    Returns a ``{column_name: description}`` map; empty when no columns are
    provided. Batches that fail are simply skipped.
    """
    if not columns:
        return {}

    profiling = columns_profiling_samples or {}
    batches = [
        columns[i : i + _DESCRIPTION_BATCH_SIZE]
        for i in range(0, len(columns), _DESCRIPTION_BATCH_SIZE)
    ]

    descriptions: dict[str, str] = {}
    if len(batches) == 1:
        return _describe_column_batch(batches[0], profiling)

    max_workers = min(len(batches), _DESCRIPTION_MAX_WORKERS)
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [
            pool.submit(copy_context().run, _describe_column_batch, batch, profiling)
            for batch in batches
        ]
        for future in as_completed(futures):
            descriptions.update(future.result())

    return descriptions


def _own_description(col: dict[str, Any]) -> str:
    """The column's own description, not one borrowed from its attributes."""
    raw = col["own_description"] if "own_description" in col else col.get("description")
    return (raw or "").strip()


def lacks_description(col: dict[str, Any]) -> bool:
    """Whether a column's own description is blank or merely repeats its name."""
    description = _own_description(col)
    return not description or description.casefold() == col.get("name", "").casefold()


def fill_missing_column_descriptions(
    table_id: str,
    columns: list[dict[str, Any]],
    columns_profiling_samples: dict[str, dict[str, Any]] | None = None,
    *,
    table_name: str | None = None,
) -> list[str]:
    """Give each of *columns* lacking a description a short generated one.

    The description is stored on the Column itself, and each written column
    dict is updated in place so the caller's prompts see it. The Column and
    Table rows of the data VDB embed that text, so they are refreshed.
    Returns the names of the columns written.
    """
    undocumented = [
        col for col in columns if col.get("name") and lacks_description(col)
    ]
    generated = _generate_column_descriptions(undocumented, columns_profiling_samples)
    missing = [col["name"] for col in undocumented if col["name"] not in generated]
    # A partial batch often misses a short identifier. Use table context
    # without samples, once per table. Avoid a retry storm on a total outage.
    if table_name and generated and missing:
        fields = [
            {"name": c["name"], "type": c.get("data_type")}
            for c in undocumented
            if c["name"] in missing
        ]
        generated.update(
            describe_columns(
                localized_prompt(_DESCRIPTION_SYSTEM, _DESCRIPTION_SYSTEM_ZH),
                json.dumps(
                    {"table": table_name, "columns": fields}, ensure_ascii=False
                ),
                missing,
            )
        )
        missing = [name for name in missing if name not in generated]
    if missing:
        logger.warning(
            "Table %s has columns without generated descriptions: %s", table_id, missing
        )
    if not generated:
        return []
    written_ids = store_column_descriptions(table_id, generated)
    written: list[str] = []
    for col in undocumented:
        if col.get("id") in written_ids:
            col["description"] = col["own_description"] = generated[col["name"]]
            written.append(col["name"])
    if written_ids:
        try:
            refresh_catalog_embeddings([*written_ids, table_id])
        except Exception:
            logger.warning(
                "data VDB refresh after describing columns of table %s failed",
                table_id,
                exc_info=True,
            )
    return written


def fill_missing_table_description(table: dict[str, Any], description: str) -> None:
    if not description or not store_missing_table_description(table["id"], description):
        return
    table["description"] = description
    try:
        refresh_catalog_embeddings([table["id"]])
    except Exception:
        logger.warning(
            "Could not refresh catalog vector for table %s", table["id"], exc_info=True
        )


def column_attribute_specs(
    columns: list[dict[str, Any]],
    fks: list[dict[str, Any]],
    suggested_fk_columns: set[str] | None = None,
) -> list[ColumnAttributeSpec]:
    """Non-FK columns mapped 1:1 to ColumnAttribute candidates.

    A spec carries the column's own description as evidence for the Term
    prompt only; the attribute's description is written after FK resolution.
    """
    fk_cols = fk_source_columns(fks)
    if suggested_fk_columns:
        fk_cols |= suggested_fk_columns
    return [
        ColumnAttributeSpec(
            source_column=name,
            name=_column_to_attr_name(name),
            datatype=str(col.get("data_type") or ""),
            column_description=None
            if lacks_description(col)
            else _own_description(col),
        )
        for col in columns
        if (name := col.get("name", "")) and name not in fk_cols
    ]


def fk_target_table_names(fks: list[dict[str, Any]]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for fk in fks:
        tgt = fk.get("target_table")
        if tgt and tgt not in seen:
            seen.add(tgt)
            out.append(tgt)
    return out


def _column_to_attr_name(column_name: str) -> str:
    parts = re.split(r"[_\s]+", column_name.strip())
    if not parts:
        return column_name
    return parts[0].lower() + "".join(p.capitalize() for p in parts[1:] if p)
