"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_react_followup_output.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

A count follow-up must not silently become a distinct detail listing."""

from __future__ import annotations

import pytest
import sqlglot

from semanexus.retrieval.text_to_sql.react import loop
from semanexus.retrieval.text_to_sql.react import run_sql as run_sql_module
from semanexus.retrieval.text_to_sql.react.context import ToolContext
from semanexus.retrieval.text_to_sql.react.followup_output import (
    count_follow_up_rejection,
)
from semanexus.retrieval.text_to_sql.tests.react_fakes import (
    FakeCatalog,
    SHOP_CATALOG,
    SHOP_SCRIPT,
    SQLiteConnector,
    show_shop_tables,
)


def _context(
    prior: str = "青禾村党员中有多少位65岁以上的",
    latest: str = "按身份证去重，查询年龄字段",
) -> str:
    return f"draft\n\nEARLIER USER QUESTIONS:\n- {prior}\n\nLATEST FOLLOW-UP: {latest}"


def test_distinct_details_are_rejected_for_count_followup() -> None:
    statement = sqlglot.parse_one(
        "SELECT DISTINCT ON (src_008) src_010 FROM biz_party_member", read="postgres"
    )
    assert count_follow_up_rejection(_context(), statement).startswith("Not accepted")


def test_count_and_count_over_distinct_subquery_are_allowed() -> None:
    queries = [
        "SELECT COUNT(DISTINCT src_008) FROM biz_party_member",
        "SELECT COUNT(*) FROM (SELECT DISTINCT src_008 FROM biz_party_member) t",
    ]
    for sql in queries:
        assert count_follow_up_rejection(_context(), sqlglot.parse_one(sql)) is None


def test_detail_and_independent_requests_are_not_blocked() -> None:
    statement = sqlglot.parse_one("SELECT DISTINCT src_010 FROM biz_party_member")
    assert (
        count_follow_up_rejection(_context(latest="请列出每位党员的年龄"), statement)
        is None
    )
    assert (
        count_follow_up_rejection(_context(latest="改为查询年龄列表"), statement)
        is None
    )
    assert (
        count_follow_up_rejection(
            _context(prior="党员多少岁", latest="查询年龄字段"), statement
        )
        is None
    )
    assert count_follow_up_rejection("列出年龄", statement) is None


def test_submit_refuses_details_then_accepts_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        run_sql_module, "catalog_for", lambda *_: FakeCatalog(SHOP_CATALOG)
    )
    connector = SQLiteConnector(SHOP_SCRIPT)
    ctx = show_shop_tables(
        ToolContext(
            connectors=[connector],
            question=_context(
                prior="有多少位客户？", latest="按身份去重，查询状态字段"
            ),
        )
    )
    message, submission = loop.submit(ctx, "SELECT DISTINCT status FROM customers")
    assert message.startswith("Not accepted")
    assert submission is None
    assert connector.executed == []

    message, submission = loop.submit(
        ctx, "SELECT COUNT(DISTINCT customer_id) FROM customers"
    )
    assert message == "Accepted."
    assert submission is not None
