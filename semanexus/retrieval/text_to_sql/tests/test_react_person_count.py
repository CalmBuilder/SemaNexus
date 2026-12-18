# SPDX-License-Identifier: Apache-2.0

import pytest
from sqlglot import parse_one

from semanexus.retrieval.text_to_sql.react import loop, person_count, run_sql
from semanexus.retrieval.text_to_sql.react.context import ToolContext
from semanexus.retrieval.text_to_sql.tests.react_fakes import (
    FakeCatalog,
    SQLiteConnector,
)

_TABLE = {
    "name": "attendance",
    "database_name": "shop",
    "pk": ["record_id"],
    "columns": [
        {"id": "c-person", "name": "employee_id"},
        {"id": "c-record", "name": "record_id"},
    ],
}


@pytest.fixture
def ctx(monkeypatch: pytest.MonkeyPatch) -> ToolContext:
    connector = SQLiteConnector(
        "CREATE TABLE attendance(record_id INT, employee_id INT);"
        "INSERT INTO attendance VALUES (1, 10), (2, 10), (3, 20);"
    )
    monkeypatch.setattr(
        run_sql,
        "catalog_for",
        lambda *_: FakeCatalog({"attendance": ["record_id", "employee_id"]}),
    )
    monkeypatch.setattr(
        person_count,
        "fetch_tags_map",
        lambda kind, ids: (
            {"c-person": [{"name": "Person identifier"}]}
            if kind == "column" and "c-person" in ids
            else {}
        ),
    )
    monkeypatch.delenv("TEXT_TO_SQL_REACT_REQUIREMENTS_CHECK", raising=False)
    context = ToolContext(connectors=[connector], seen_tables={"attendance": _TABLE})
    context.show_table(None, "attendance")
    return context


@pytest.mark.parametrize(
    "question",
    [
        "How many employees attended?",
        "How many of the employees attended?",
        "Of the employees on this shift, how many attended?",
        "Among all employees on this shift, how many attended?",
        "参加的员工有多少人？",
    ],
)
def test_count_repair_uses_tagged_identity_for_both_languages(
    ctx: ToolContext, question: str
) -> None:
    ctx.question = question
    wrong = "SELECT COUNT(*) AS total FROM attendance"
    message, submission = loop.submit(ctx, wrong)
    assert submission is None
    assert "'employee_id'" in message
    ctx.last_answer_attempt = True
    assert loop.submit(ctx, wrong)[1] is None
    assert (
        loop.submit(ctx, "SELECT COUNT(DISTINCT record_id) FROM attendance")[1] is None
    )
    assert ctx.connectors[0].executed == []
    _, submission = loop.submit(
        ctx, "SELECT COUNT(DISTINCT employee_id) AS total FROM attendance"
    )
    assert submission.db_response.result == ['[{"total":2}]']


@pytest.mark.parametrize(
    "question",
    ["How many employee records are there?", "员工出勤记录有多少条？"],
)
def test_explicit_record_count_keeps_record_grain(
    ctx: ToolContext, question: str
) -> None:
    ctx.question = question
    _, submission = loop.submit(ctx, "SELECT COUNT(*) AS total FROM attendance")
    assert submission.db_response.result == ['[{"total":3}]']


def test_no_identity_tag_does_not_imply_person_grain(
    ctx: ToolContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx.question = "How many employees attended?"
    monkeypatch.setattr(person_count, "fetch_tags_map", lambda *_: {})
    statement = parse_one("SELECT COUNT(*) FROM attendance")
    assert person_count.person_count_rejection(ctx, statement, "shop") is None


def test_an_identity_primary_key_and_preaggregated_counts_are_accepted(
    ctx: ToolContext,
) -> None:
    ctx.question = "How many employees attended?"
    ctx.seen_tables["attendance"] = {**_TABLE, "pk": ["employee_id"]}
    statement = parse_one("SELECT COUNT(*) FROM attendance")
    assert person_count.person_count_rejection(ctx, statement, "shop") is None
    ctx.seen_tables["attendance"] = _TABLE
    grouped = parse_one(
        "SELECT COUNT(*) FROM (SELECT DISTINCT employee_id FROM attendance) AS people"
    )
    assert person_count.person_count_rejection(ctx, grouped, "shop") is None
