# SPDX-License-Identifier: Apache-2.0

"""Keep record counts from being submitted as person counts on tagged tables."""

from __future__ import annotations

import logging
import re

from sqlalchemy.exc import SQLAlchemyError
from sqlglot import exp

from semanexus.dal.tags import TARGET_COLUMN, fetch_tags_map
from semanexus.retrieval.text_to_sql.react.context import ToolContext

logger = logging.getLogger(__name__)

PERSON_IDENTIFIER_TAG = "Person identifier"

_PERSON_NOUNS = (
    r"(?:people|persons|workers|employees|residents|members|users|patients|students|"
    r"participants|customers)\b(?!\s+(?:records?|rows?|entries?|accounts?)\b)"
)
_ENGLISH_PERSON_COUNT = re.compile(
    r"\b(?:how many|(?:the )?(?:total )?number of|count)\s+"
    r"(?:of\s+(?:the\s+)?)?"
    r"(?:(?:distinct|unique|different|individual|active|registered)\s+)*"
    + _PERSON_NOUNS
    + r"|\b(?:of|among)\s+(?:(?:the|all)\s+)?"
    + _PERSON_NOUNS
    + r"[^.?!,;]{0,120}[,;]\s*how many\b",
    re.IGNORECASE,
)
_CHINESE_PERSON_COUNT = re.compile(
    r"(?:几|多少)(?:位|名|人(?!民币))|"
    r"(?:人口数|人数|人员数)|"
    r"(?:务工人群|工作人员|居民|人员|员工|职工|村民|学生|患者|会员|用户)"
    r"[^。！？?]{0,80}(?:有多少(?:个)?|有几个)"
)
_RECORD_COUNT = re.compile(
    r"\b(?:how many|number of|count)\s+(?:\w+\s+){0,3}"
    r"(?:records?|rows?|entries?|accounts?)\b|"
    r"记录(?:数|量)|(?:几|多少)条",
    re.IGNORECASE,
)


def person_count_rejection(
    ctx: ToolContext, statement: exp.Expression | None, database_name: str | None
) -> str | None:
    """Require distinct people for a direct row count with a known identity key.

    A label is an explicit semantic fact about a catalog column. Never guess
    identity from a column name, statistics or free-text description.
    """
    if not isinstance(statement, exp.Select) or statement.args.get("joins"):
        return None
    if not (
        _ENGLISH_PERSON_COUNT.search(ctx.question)
        or _CHINESE_PERSON_COUNT.search(ctx.question)
    ) or _RECORD_COUNT.search(ctx.question):
        return None
    source = statement.args.get("from_")
    if source is None or not isinstance(source.this, exp.Table):
        return None
    if statement.args.get("with_"):
        return None
    projections = [projection.unalias() for projection in statement.expressions]
    counts = [
        projection for projection in projections if isinstance(projection, exp.Count)
    ]
    if len(counts) != 1:
        return None
    operand = counts[0].this
    distinct_column = None
    if isinstance(operand, exp.Distinct):
        # Only a declared single-column record primary key can be proven
        # equivalent to COUNT(*) here. Other distinct expressions may be valid.
        if len(operand.expressions) != 1 or not isinstance(
            operand.expressions[0], exp.Column
        ):
            return None
        distinct_column = operand.expressions[0].name.casefold()
    elif not isinstance(operand, (exp.Star, exp.Column, exp.Literal)):
        return None

    table = source.this
    matches = [
        item
        for item in ctx.seen_tables.values()
        if item.get("database_name") == database_name
        and str(item.get("name") or "").casefold() == table.name.casefold()
        and (
            not table.db
            or str(item.get("schema_name") or "").casefold() == table.db.casefold()
        )
    ]
    if len(matches) != 1:
        return None
    catalog_table = matches[0]
    primary_key = tuple(str(c).casefold() for c in catalog_table.get("pk") or ())
    if distinct_column is not None and primary_key != (distinct_column,):
        return None
    columns = {
        str(column["id"]): column["name"]
        for column in catalog_table.get("columns") or []
        if column.get("id") and column.get("name")
    }
    try:
        tags = fetch_tags_map(TARGET_COLUMN, list(columns))
    except SQLAlchemyError:
        logger.warning(
            "Could not read the person identifier's catalog tag", exc_info=True
        )
        return None
    keys = [
        name
        for column_id, name in columns.items()
        if any(
            tag.get("name") == PERSON_IDENTIFIER_TAG for tag in tags.get(column_id, ())
        )
    ]
    if len(keys) != 1:
        return None
    key = keys[0]
    if primary_key == (key.casefold(),):
        return None
    return (
        f"Not accepted. The question counts people, but the query counts records. "
        f"The catalog marks {key!r} as this table's person identifier. Count distinct "
        "people using that column, keeping the requested filters and grouping."
    )
