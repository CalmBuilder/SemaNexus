# SPDX-License-Identifier: Apache-2.0

"""Use explicit table scope labels to distinguish populations that share fields."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from unicodedata import normalize

from sqlalchemy.exc import SQLAlchemyError
from sqlglot import exp

from semanexus.dal.tags import TARGET_TABLE, fetch_tags_map

if TYPE_CHECKING:
    from semanexus.retrieval.text_to_sql.react.context import ToolContext

logger = logging.getLogger(__name__)
_SCOPE_PREFIX = "Scope:"
_SUBSET_TAG = "Population subset"
_UNCLEAR_SCOPE = re.compile(
    r"\b(?:except|excluding|without|not|versus|vs|compare)\b|排除|不含|不包括|除外|对比"
)


@dataclass(frozen=True)
class SourceScope:
    id: str
    database: str
    schema: str
    table: str
    aliases: tuple[str, ...]
    subset: bool = False

    @property
    def qualified_table(self) -> str:
        return f"{self.schema}.{self.table}" if self.schema else self.table


def load_source_scopes(ctx: ToolContext, tables: list[dict[str, Any]]) -> None:
    """Remember table scope labels for the catalog candidates in this question."""
    if not ctx.question.strip():
        return
    pending = {str(t["id"]): t for t in tables if str(t["id"]) not in ctx.source_scopes}
    if not pending:
        return
    try:
        tags = fetch_tags_map(TARGET_TABLE, list(pending))
    except SQLAlchemyError:
        logger.warning("Could not read source scope labels", exc_info=True)
        return
    for table_id, table in pending.items():
        names = [tag["name"] for tag in tags.get(table_id, ())]
        scoped_names = [
            name.removeprefix(_SCOPE_PREFIX).strip()
            for name in names
            if name.startswith(_SCOPE_PREFIX)
        ]
        aliases = tuple(
            alias for alias in scoped_names if any(char.isalpha() for char in alias)
        )
        ctx.source_scopes[table_id] = (
            SourceScope(
                table_id,
                str(table.get("database_name") or ""),
                str(table.get("schema_name") or ""),
                str(table["name"]),
                aliases,
                subset=_SUBSET_TAG in names,
            )
            if aliases
            else None
        )


def _alias_spans(alias: str, question: str) -> list[tuple[int, int]]:
    phrase = normalize("NFKC", alias).casefold()
    pattern = r"\s+".join(re.escape(word) for word in phrase.split())
    if phrase[0].isascii() and phrase[0].isalnum():
        pattern = r"(?<![\w])" + pattern
    if phrase[-1].isascii() and phrase[-1].isalnum():
        pattern += (r"s?" if not phrase.endswith("s") else "") + r"(?![\w])"
    return [match.span() for match in re.finditer(pattern, question)]


def matching_scope(ctx: ToolContext, database: str | None) -> SourceScope | None:
    """Select only an unambiguous scope named in the user's question."""
    question = normalize("NFKC", ctx.question).casefold()
    if _UNCLEAR_SCOPE.search(question):
        return None
    sources = [
        source
        for source in ctx.source_scopes.values()
        if source is not None and (database is None or source.database == database)
    ]
    for source in sources:
        # A physical table explicitly chosen by the user takes precedence over
        # the automatic scope preference.
        if (source.schema and _alias_spans(source.qualified_table, question)) or any(
            f"{quote}{source.table.casefold()}{quote}" in question
            for quote in ('"', "`")
        ):
            return None
    matches = [
        (start, end, source)
        for source in sources
        for alias in source.aliases
        for start, end in _alias_spans(alias, question)
    ]
    selected = {
        source
        for start, end, source in matches
        if not any(
            other_start <= start
            and end <= other_end
            and (other_start, other_end) != (start, end)
            for other_start, other_end, _ in matches
        )
    }
    return next(iter(selected)) if len(selected) == 1 else None


def source_scope_rejection(
    ctx: ToolContext, statement: exp.Expression | None, database: str | None
) -> str | None:
    """Hold back direct aggregates that substitute a labelled subset."""
    if not isinstance(statement, exp.Select) or statement.args.get("joins"):
        return None
    if (
        statement.args.get("with_")
        or sum(1 for _ in statement.find_all(exp.Table)) != 1
    ):
        return None
    from_clause = statement.args.get("from_")
    if from_clause is None or not isinstance(from_clause.this, exp.Table):
        return None
    if not any(projection.find(exp.AggFunc) for projection in statement.expressions):
        return None
    expected = matching_scope(ctx, database)
    if expected is None:
        return None

    table = from_clause.this
    selected = [
        source
        for source in ctx.source_scopes.values()
        if source is not None
        and source.database == expected.database
        and source.table.casefold() == table.name.casefold()
        and (not table.db or source.schema.casefold() == table.db.casefold())
    ]
    if len(selected) != 1 or selected[0].id == expected.id or not selected[0].subset:
        return None
    return (
        f"Not accepted. The catalog associates the requested scope with "
        f"{expected.qualified_table!r}. The query selects {selected[0].qualified_table!r}, "
        "which is marked as a different population subset. Use the matching source and keep "
        "the question's filters and grouping."
    )
