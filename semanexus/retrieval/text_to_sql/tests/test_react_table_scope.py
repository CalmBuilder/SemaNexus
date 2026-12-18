# SPDX-License-Identifier: Apache-2.0

import pytest
from sqlglot import parse_one

from semanexus.retrieval.text_to_sql.react import loop, run_sql, table_scope
from semanexus.retrieval.text_to_sql.react.context import ToolContext
from semanexus.retrieval.text_to_sql.react.table_scope import (
    SourceScope,
    matching_scope,
    source_scope_rejection,
)
from semanexus.retrieval.text_to_sql.tests.react_fakes import (
    FakeCatalog,
    SQLiteConnector,
)


@pytest.fixture
def ctx(monkeypatch: pytest.MonkeyPatch) -> ToolContext:
    connector = SQLiteConnector(
        "CREATE TABLE customers(id INTEGER, vip INTEGER);"
        "INSERT INTO customers VALUES (1, 0), (2, 0), (3, 1);"
        "CREATE TABLE vip_members(id INTEGER);"
        "INSERT INTO vip_members VALUES (3);"
    )
    monkeypatch.setattr(
        run_sql,
        "catalog_for",
        lambda *_: FakeCatalog({"customers": ["id", "vip"], "vip_members": ["id"]}),
    )
    monkeypatch.delenv("TEXT_TO_SQL_REACT_REQUIREMENTS_CHECK", raising=False)
    scope_context = ToolContext(connectors=[connector], database_name="shop")
    scope_context.source_scopes = {
        "all": SourceScope("all", "shop", "", "customers", ("customers", "客户")),
        "vip": SourceScope(
            "vip",
            "shop",
            "",
            "vip_members",
            ("VIP customers", "贵宾客户"),
            subset=True,
        ),
    }
    scope_context.show_table(None, "customers")
    scope_context.show_table(None, "vip_members")
    return scope_context


@pytest.mark.parametrize(
    "question", ["How many customers are there?", "一共有多少客户？"]
)
def test_count_of_all_customers_cannot_substitute_the_tagged_subset(
    ctx: ToolContext, question: str
) -> None:
    ctx.question = question
    bad_query = "SELECT COUNT(*) AS total FROM vip_members"
    message, answer = loop.submit(ctx, bad_query)
    assert answer is None
    assert "different population subset" in message
    ctx.last_answer_attempt = True
    assert loop.submit(ctx, bad_query)[1] is None
    assert ctx.connectors[0].executed == []
    _, answer = loop.submit(ctx, "SELECT COUNT(*) AS total FROM customers")
    assert answer.db_response.result == ['[{"total":3}]']


@pytest.mark.parametrize(
    "question", ["How many VIP customers?", "一共有多少贵宾客户？"]
)
def test_a_specific_subset_can_use_its_own_table_or_a_filtered_full_table(
    ctx: ToolContext, question: str
) -> None:
    ctx.question = question
    assert matching_scope(ctx, "shop").id == "vip"
    for sql in (
        "SELECT COUNT(*) AS total FROM vip_members",
        "SELECT COUNT(*) AS total FROM customers WHERE vip = 1",
    ):
        _, answer = loop.submit(ctx, sql)
        assert answer.db_response.result == ['[{"total":1}]']


@pytest.mark.parametrize(
    "question",
    [
        "Compare customers and VIP customers",
        "Use `vip_members` to count customers",
        "How many customers excluding VIP customers?",
        "How many rows?",
    ],
)
def test_comparisons_explicit_tables_and_unmatched_questions_have_no_override(
    ctx: ToolContext, question: str
) -> None:
    ctx.question = question
    assert matching_scope(ctx, "shop") is None
    assert (
        source_scope_rejection(
            ctx, parse_one("SELECT COUNT(*) FROM vip_members"), "shop"
        )
        is None
    )


def test_identical_scope_names_on_two_sources_do_not_pick_one(ctx: ToolContext) -> None:
    ctx.question = "How many customers?"
    ctx.source_scopes["other"] = SourceScope("other", "shop", "", "crm", ("customers",))
    assert matching_scope(ctx, "shop") is None
    assert matching_scope(ctx, "other") is None


def test_plural_alias_recognizes_the_registered_population_and_not_a_prefix() -> None:
    ctx = ToolContext(connectors=[], question="How many monitored households?")
    expected = SourceScope(
        "subset",
        "db",
        "public",
        "monitoring",
        ("monitored household",),
        subset=True,
    )
    ctx.source_scopes["subset"] = expected
    assert matching_scope(ctx, "db") == expected
    ctx.question = "How many monitored householdships?"
    assert matching_scope(ctx, "db") is None


def test_scope_labels_are_loaded_only_for_expanded_tables(
    ctx: ToolContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx.question = "List the customers"
    calls = []

    def read(kind: str, ids: list[str]) -> dict:
        calls.append((kind, ids))
        return {"other": [{"name": "Scope:customers"}, {"name": "Population subset"}]}

    monkeypatch.setattr(table_scope, "fetch_tags_map", read)
    tables = [
        {
            "id": "other",
            "name": "customers_archive",
            "database_name": "archive",
            "schema_name": "public",
        }
    ]
    table_scope.load_source_scopes(ctx, tables)
    table_scope.load_source_scopes(ctx, tables)
    assert calls == [("table", ["other"])]
    assert matching_scope(ctx, "archive").subset
