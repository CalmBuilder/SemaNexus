# SPDX-License-Identifier: Apache-2.0

import json
import sqlite3

import pandas as pd
from langchain_core.messages import BaseMessage
from pytest import MonkeyPatch, fail, mark
from sqlglot import parse_one

from semanexus.retrieval.text_to_sql.react import catalog, scope_review
from semanexus.retrieval.text_to_sql.react.context import ToolContext
from semanexus.retrieval.text_to_sql.react.scope_review import ScopeReview


def test_count_review_checks_candidate_definitions_without_sending_sample_rows(
    monkeypatch: MonkeyPatch,
) -> None:
    touched = []
    statement = parse_one("SELECT state, COUNT(*) FROM data.requests GROUP BY state")
    ctx = ToolContext(
        connectors=[],
        question="How many requests were there?",
        interactive_clarification=True,
    )
    ctx.seen_tables["1"] = {
        "database_name": "test",
        "schema_name": "data",
        "name": "requests",
        "pk": ["id"],
        "description": "The received requests.",
        "columns": [{"name": "id", "sample_values": ["private-example"]}],
    }
    ctx.seen_tables["2"] = {
        "database_name": "test",
        "schema_name": "data",
        "name": "responses",
        "description": "Completed responses to requests.",
        "columns": [{"name": "request_id"}],
    }
    ctx.seen_tables["3"] = {
        "database_name": "other",
        "schema_name": "data",
        "name": "unrelated",
    }

    def review(
        _llm: object,
        messages: list[BaseMessage],
        _schema: type[ScopeReview],
        *,
        attempts: int,
    ) -> ScopeReview:
        assert attempts == 1
        payload = json.loads(str(messages[1].content))
        assert set(payload["catalog"]) == {"data.requests", "data.responses"}
        assert "private-example" not in str(messages[1].content)
        touched.append(payload["question"])
        return ScopeReview(
            correction="Report both all requests and requests with completed responses.",
            sources=["data.requests", "data.responses"],
        )

    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(scope_review, "safe_invoke_with_structured_output", review)

    result = scope_review.review_counting_scope(ctx, statement, "test")
    assert result is not None and "completed responses" in result.feedback
    assert scope_review.review_counting_scope(ctx, statement, "test") is None
    assert touched == [ctx.question]


def test_count_review_discovers_small_catalog_peers_and_ignores_unknown_sources(
    monkeypatch: MonkeyPatch,
) -> None:
    class Schema:
        tables_df = pd.DataFrame({"id": ["1", "2"]})

    ctx = ToolContext(
        connectors=[],
        locale="zh-CN",
        question="有多少个登记？",
        interactive_clarification=True,
        schemas={"test": {"data": Schema()}},
    )
    statement = parse_one(
        "SELECT state, COUNT(*) FROM data.registration GROUP BY state"
    )

    def fetch(ids: list[str]) -> list[dict]:
        assert ids == ["1", "2"]
        return [
            {"database_name": "test", "schema_name": "data", "name": "registration"},
            {"database_name": "test", "schema_name": "data", "name": "completed"},
        ]

    def review(
        _llm: object,
        messages: list[BaseMessage],
        _schema: type[ScopeReview],
        *,
        attempts: int,
    ) -> ScopeReview:
        assert "data.completed" in str(messages[1].content)
        return ScopeReview(correction="需要补充另一种口径。", sources=["data.unknown"])

    monkeypatch.setattr(scope_review, "fetch_tables_by_ids", fetch)
    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(scope_review, "safe_invoke_with_structured_output", review)
    assert scope_review.review_counting_scope(ctx, statement, "test") is None


def test_counting_measures_keep_whole_and_subset_independent() -> None:
    measures = [
        scope_review.MeasureQuery(
            label="全部请求", sql="SELECT COUNT(*) FROM requests"
        ),
        scope_review.MeasureQuery(
            label="有回复的请求",
            sql="SELECT COUNT(*) FROM requests r WHERE EXISTS "
            "(SELECT 1 FROM replies p WHERE p.request_id = r.id)",
        ),
    ]
    sql = scope_review._combine_measures(measures, "sqlite")
    assert sql
    with sqlite3.connect(":memory:") as conn:
        conn.executescript(
            "CREATE TABLE requests(id int); INSERT INTO requests VALUES (1),(2),(3);"
            "CREATE TABLE replies(request_id int); INSERT INTO replies VALUES (1),(1);"
        )
        assert conn.execute(sql).fetchone() == (3, 1)


def test_counting_measures_refuse_non_scalar_or_repeated_definitions() -> None:
    first = scope_review.MeasureQuery(
        label="First", sql="SELECT COUNT(*) FROM requests"
    )
    duplicate = scope_review.MeasureQuery(
        label="Second", sql="SELECT COUNT(*) AS alternative FROM requests"
    )
    assert scope_review._combine_measures([first, duplicate], "postgres") is None
    invalid = scope_review.MeasureQuery(label="Other", sql="SELECT * FROM requests")
    assert scope_review._combine_measures([first, invalid], "postgres") is None


def test_preserves_four_scopes_and_rejects_unknown_sources(
    monkeypatch: MonkeyPatch,
) -> None:
    ctx = ToolContext(
        connectors=[],
        interactive_clarification=True,
        question="How many requests were there?",
        seen_tables={
            "1": {"database_name": "test", "schema_name": "data", "name": "requests"},
            "2": {"database_name": "test", "schema_name": "data", "name": "replies"},
        },
    )
    plans = [
        scope_review.MeasureQuery(label=label, sql=sql)
        for label, sql in (
            ("All", "SELECT COUNT(*) FROM data.requests"),
            (
                "Answered",
                "SELECT COUNT(*) FROM data.requests r WHERE EXISTS "
                "(SELECT 1 FROM data.replies p WHERE p.request_id = r.id)",
            ),
            ("Open", "SELECT COUNT(*) FROM data.requests WHERE state='open'"),
            ("Closed", "SELECT COUNT(*) FROM data.requests WHERE state='closed'"),
        )
    ]

    def review(_llm, messages, _schema, *, attempts):
        assert "draft_sql" not in json.loads(messages[1].content)
        return scope_review.MeasurePlan(measures=plans)

    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(scope_review, "safe_invoke_with_structured_output", review)
    result = scope_review.review_counting_scope(
        ctx, parse_one(plans[0].sql), "test", "postgres"
    )

    assert result is not None
    assert result.labels == ("All", "Answered", "Open", "Closed")
    assert result.sql and 'AS "Closed"' in result.sql
    assert ctx.was_shown("data", "replies")
    ctx.scope_reviewed = False
    plans[-1].sql = "SELECT COUNT(*) FROM data.unseen"
    rejected = scope_review.review_counting_scope(
        ctx, parse_one(plans[0].sql), "test", "postgres"
    )
    assert rejected and rejected.sql is None and rejected.labels == result.labels
    assert not ctx.was_shown("data", "unseen")


def test_equivalent_sources_supply_a_missing_disclosure_without_an_extra_scope() -> (
    None
):
    sql = scope_review._combine_measures(
        [
            scope_review.MeasureQuery(
                label="Network users",
                sql="SELECT users FROM quarterly WHERE period='2024/Q4'",
                fallback_sql=["SELECT users FROM annual WHERE period='2024'"],
            ),
            scope_review.MeasureQuery(
                label="Plan users", sql="SELECT users FROM plans WHERE period='2024-12'"
            ),
        ],
        "sqlite",
    )
    assert sql
    with sqlite3.connect(":memory:") as conn:
        conn.executescript(
            "CREATE TABLE quarterly(period text, users int);"
            "INSERT INTO quarterly VALUES ('2024/Q4',NULL);"
            "CREATE TABLE annual(period text, users int);"
            "INSERT INTO annual VALUES ('2024',125);"
            "CREATE TABLE plans(period text, users int);"
            "INSERT INTO plans VALUES ('2024-12',173);"
        )
        assert conn.execute(sql).fetchone() == (125, 173)


def test_scope_relationships_use_specific_entity_keys() -> None:
    catalog = {
        "data.request": {
            "primary_key": ["reference_no"],
            "columns": {"reference_no": ""},
        },
        "data.reply": {
            "primary_key": ["id"],
            "columns": {"id": "", "reference_no": ""},
        },
        "data.location": {"primary_key": ["id"], "columns": {"id": ""}},
    }

    scope_review._add_shared_keys(catalog)

    assert catalog["data.request"]["possible_related_tables"] == [
        {"table": "data.reply", "shared_key": ["reference_no"]}
    ]
    assert "possible_related_tables" not in catalog["data.location"]


def test_linked_outcomes_preserve_base_filters_and_count_each_entity_once() -> None:
    whole = scope_review.MeasureQuery(
        label="All requests",
        sql="SELECT COUNT(*) FROM requests WHERE submitted_year = 2024",
    )
    catalog = {
        "requests": {
            "description": "Received requests",
            "columns": {"request_no": "Unique application number"},
            "possible_related_tables": [
                {"table": "replies", "shared_key": ["request_no"]},
                {"table": "external_archive", "shared_key": ["request_no"]},
            ],
        },
        "replies": {
            "description": "Replies to the received requests",
            "columns": {"request_no": "Application receiving the reply"},
        },
        "external_archive": {
            "description": "Archived requests received by a separate agency",
            "columns": {"request_no": "Application number used by that agency"},
        },
    }

    measures = scope_review._add_outcomes(
        [whole],
        [scope_review.LinkedOutcome(label="With reply", detail_table="replies")],
        catalog,
        "sqlite",
    )
    assert [measure.label for measure in measures] == ["All requests", "With reply"]
    sql = scope_review._combine_measures(measures, "sqlite")
    assert sql
    with sqlite3.connect(":memory:") as conn:
        conn.executescript(
            "CREATE TABLE requests(request_no int, submitted_year int);"
            "INSERT INTO requests VALUES (1,2024),(2,2024),(3,2023);"
            "CREATE TABLE replies(request_no int);"
            "INSERT INTO replies VALUES (1),(1),(3);"
        )
        assert conn.execute(sql).fetchone() == (2, 1)


@mark.parametrize(
    "question",
    ["请问有多少条记录？只要总数。", "How many records? Give just the total."],
)
def test_explicit_total_does_not_expand_scopes(
    question: str, monkeypatch: MonkeyPatch
) -> None:
    ctx = ToolContext(
        connectors=[],
        question=question,
        interactive_clarification=True,
        last_answer_attempt=True,
        seen_tables={"1": {"database_name": "test", "name": "requests"}},
    )

    def review(_llm, messages, _schema, *, attempts):
        assert json.loads(messages[1].content)["explicit_total_only"]
        return scope_review.MeasurePlan(
            measures=[
                scope_review.MeasureQuery(
                    label="Total", sql="SELECT COUNT(*) FROM requests"
                )
            ],
            linked_outcomes=[
                scope_review.LinkedOutcome(label="With reply", detail_table="replies")
            ],
        )

    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(scope_review, "safe_invoke_with_structured_output", review)
    stmt = parse_one("SELECT COUNT(*) FROM requests")
    result = scope_review.review_counting_scope(ctx, stmt, "test")
    assert result is not None and result.labels == ("Total",)


@mark.parametrize("explicit", [False, True])
def test_published_metric_peer_check_preserves_explicit_scope(
    monkeypatch: MonkeyPatch, explicit: bool
) -> None:
    ctx = ToolContext(
        connectors=[],
        question="How many active users?" if explicit else "How many users?",
        interactive_clarification=True,
        seen_tables={
            name: {"database_name": "test", "name": name}
            for name in ("usage_stats", "registration_stats")
        },
    )
    active = scope_review.MeasureQuery(
        label="Active", sql="SELECT people FROM usage_stats"
    )
    registered = scope_review.MeasureQuery(
        label="Registered", sql="SELECT people FROM registration_stats"
    )

    def review(_llm, messages, _schema, *, attempts):
        payload = json.loads(messages[1].content)
        if "already_counted" in payload:
            assert payload["already_counted"]["label"] == "Active"
            return scope_review.MeasurePlan(measures=[] if explicit else [registered])
        return scope_review.MeasurePlan(measures=[active])

    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(scope_review, "safe_invoke_with_structured_output", review)
    result = scope_review.review_counting_scope(
        ctx, parse_one("SELECT people FROM usage_stats LIMIT 1"), "test", "sqlite"
    )
    assert result and result.sql
    assert result.labels == (("Active",) if explicit else ("Active", "Registered"))


def test_missing_population_cannot_fall_back_to_broader_category() -> None:
    query = scope_review.MeasureQuery(
        label="Qualified",
        sql="SELECT people FROM monthly WHERE segment='qualified'",
        fallback_sql=["SELECT people FROM monthly WHERE segment='all'"],
    )
    sql = scope_review._combine_measures([query], "sqlite")
    assert sql and "'all'" not in sql


@mark.parametrize(
    "locale, suffix", [("zh-CN", "（按主表对象计）"), ("en", " (base entities)")]
)
def test_missing_linked_definition_inherits_event_date(
    monkeypatch: MonkeyPatch,
    locale: str,
    suffix: str,
) -> None:
    ctx = ToolContext(
        connectors=[],
        locale=locale,
        question="How many applications were filed in 2024?",
        interactive_clarification=True,
        seen_tables={
            "1": {
                "database_name": "test",
                "name": "applications",
                "pk": ["application_no"],
                "columns": [{"name": "application_no"}],
            },
            "2": {
                "database_name": "test",
                "name": "approvals",
                "columns": [{"name": "application_no"}],
            },
        },
    )

    def review(_llm, messages, schema, *, attempts):
        if schema is scope_review.OutcomeReview:
            assert list(json.loads(messages[1].content)["details"]) == ["approvals"]
            return schema(
                linked_outcomes=[
                    scope_review.LinkedOutcome(
                        label="Approved", detail_table="approvals"
                    )
                ]
            )
        return schema(
            measures=[
                scope_review.MeasureQuery(
                    label="All",
                    sql="SELECT COUNT(*) FROM applications WHERE filed_year=2024",
                )
            ]
        )

    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(scope_review, "safe_invoke_with_structured_output", review)
    result = scope_review.review_counting_scope(
        ctx, parse_one("SELECT COUNT(*) FROM applications"), "test", "sqlite"
    )
    assert result and result.sql
    assert result.labels == ("All", "Approved" + suffix)
    assert result.labels[1] in result.sql
    assert result.sql.count("filed_year = 2024") == 2 and "EXISTS" in result.sql


def test_peer_cannot_duplicate_a_reported_measure(monkeypatch: MonkeyPatch) -> None:
    metric = scope_review.MeasureQuery(
        label="Active users", sql="SELECT people FROM reports"
    )
    same_label = scope_review.MeasureQuery(
        label="Active Users", sql="SELECT people FROM monthly"
    )
    same_sql = scope_review.MeasureQuery(label="Usage", sql=metric.sql)
    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(
        scope_review,
        "safe_invoke_with_structured_output",
        lambda *args, **kwargs: scope_review.MeasurePlan(
            measures=[same_label, same_sql]
        ),
    )
    request = {"question": "How many users?", "catalog": {"reports": {}, "monthly": {}}}
    assert scope_review._published_peers(request, metric, "sqlite") == []


def test_annual_count_reuses_original_event_for_related_entities(
    monkeypatch: MonkeyPatch,
) -> None:
    ctx = ToolContext(
        connectors=[],
        question="How many orders were placed in 2024?",
        interactive_clarification=True,
        seen_tables={
            "orders": {
                "database_name": "test",
                "name": "orders",
                "pk": ["order_no"],
                "columns": [
                    {"name": "order_no"},
                    {"name": "placed_at", "data_type": "timestamp"},
                ],
            },
            "shipments": {
                "database_name": "test",
                "name": "shipments",
                "pk": ["shipment_id"],
                "columns": [
                    {"name": "order_no"},
                    {"name": "shipped_at", "data_type": "date"},
                ],
            },
        },
    )

    def review(_llm, messages, schema, *, attempts):
        assert schema is scope_review.EntityCount
        assert list(json.loads(messages[1].content)["candidates"]) == ["orders"]
        return schema(
            base_table="orders",
            event_column="placed_at",
            label="Orders",
            linked_outcomes=[
                scope_review.LinkedOutcome(
                    label="Shipped orders", detail_table="shipments"
                )
            ],
        )

    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(scope_review, "safe_invoke_with_structured_output", review)
    result = scope_review.review_counting_scope(
        ctx, parse_one("SELECT COUNT(*) FROM shipments"), "test", "postgres"
    )
    assert result and result.sql and result.linked_counts
    assert result.sql.count("2024-01-01") == 2 and result.sql.count("2025-01-01") == 2
    assert "shipped_at" not in result.sql
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
            CREATE TABLE orders(order_no int, placed_at text);
            INSERT INTO orders VALUES (1,'2024-12-31'),(2,'2024-01-01'),(3,'2025-01-01');
            CREATE TABLE shipments(order_no int, shipped_at text);
            INSERT INTO shipments VALUES (1,'2025-01-05'),(1,'2025-01-06'),(3,'2025-01-07');
        """)
        assert db.execute(result.sql).fetchone() == (2, 1)


def test_period_key_does_not_link_independent_statistics() -> None:
    catalog = {
        "reports": {
            "primary_key": ["month"],
            "date_fields": ["month"],
            "columns": {"month": "", "users": ""},
        },
        "segments": {
            "primary_key": ["month", "segment"],
            "date_fields": ["month"],
            "columns": {"month": "", "segment": ""},
        },
    }
    scope_review._add_shared_keys(catalog)
    assert "possible_related_tables" not in catalog["reports"]


def test_retry_labels_merge_only_identical_scalar_definitions() -> None:
    first = scope_review.MeasureQuery(
        label="期末人数", sql="SELECT people FROM reports WHERE period = 'Q4'"
    )
    repeat = scope_review.MeasureQuery(
        label="四季度人数", sql="select people as n from reports where period='Q4'"
    )
    different = scope_review.MeasureQuery(
        label="上期人数", sql="SELECT people FROM reports WHERE period = 'Q3'"
    )
    fallback = scope_review.MeasureQuery(
        label="备用来源", sql=first.sql, fallback_sql=["SELECT people FROM annual"]
    )
    assert scope_review._distinct_measures(
        [first, repeat, different, fallback], "postgres"
    ) == [first, different, fallback]


def test_retry_after_null_merges_equal_scalar_queries_only() -> None:
    statement = parse_one(
        "SELECT (SELECT n FROM t WHERE m=12) AS a, (SELECT n FROM t WHERE m=12) AS b, (SELECT n FROM t WHERE m=11) AS c"
    )
    sql = scope_review.distinct_retry_sql(statement, "postgres")
    assert sql and parse_one(sql).named_selects == ["a", "c"]
    assert (
        scope_review.distinct_retry_sql(parse_one("SELECT a,b FROM t"), "postgres")
        is None
    )


@mark.parametrize("comparison", ["<> 'refunded'", "NOT IN ('refunded')", "= 'paid'"])
def test_scope_plan_rechecks_unseen_translated_filters_without_disclosing_samples(
    monkeypatch: MonkeyPatch, comparison: str
) -> None:
    ctx = ToolContext(
        connectors=[],
        interactive_clarification=True,
        question="How many paid orders?",
        seen_tables={
            "1": {
                "database_name": "test",
                "schema_name": "shop",
                "name": "orders",
                "columns": [
                    {
                        "name": "state",
                        "data_type": "text",
                        "sample_values_complete": True,
                        "sample_values": ["已支付", "已退款"],
                    }
                ],
            }
        },
    )
    calls = []

    def plan(_llm, messages, _schema, *, attempts):
        payload = json.loads(messages[1].content)
        calls.append(payload.get("verified_filter_values"))
        assert "已退款" not in str(payload)
        return scope_review.MeasurePlan(
            measures=[
                scope_review.MeasureQuery(
                    label="Orders",
                    sql=f"SELECT COUNT(*) FROM shop.orders AS o WHERE o.state {comparison}",
                ),
                scope_review.MeasureQuery(
                    label="Paid",
                    sql="SELECT COUNT(*) FROM shop.orders WHERE state='已支付'",
                ),
            ]
        )

    monkeypatch.setattr(scope_review, "_reviewer", object)
    monkeypatch.setattr(scope_review, "safe_invoke_with_structured_output", plan)
    result = scope_review.review_counting_scope(
        ctx,
        parse_one("SELECT COUNT(*) FROM shop.orders WHERE state='已支付'"),
        "test",
        "postgres",
    )
    assert calls == [{"shop.orders.state": ["已支付"]}]
    assert result and result.sql is None and "SELECT DISTINCT" in result.feedback
    assert result.labels == ("Orders", "Paid")


def test_scope_value_check_skips_derived_columns_and_ambiguous_sources() -> None:
    catalog = {"a.orders": {}, "b.orders": {}}
    domains = {("a.orders", "state"): {"已支付"}}
    for sql in [
        "SELECT COUNT(*) FROM orders WHERE state='paid'",
        "SELECT COUNT(*) FROM a.orders WHERE lower(state)='paid'",
        "SELECT COUNT(*) FROM (SELECT state FROM a.orders) s WHERE s.state='paid'",
        "SELECT COUNT(*) FROM a.orders WHERE state='已支付'",
    ]:
        _, unknown = scope_review._category_values(parse_one(sql), domains, catalog)
        assert not unknown


@mark.parametrize("size", [1, 16, 17])
@mark.parametrize(
    ("setting", "certified", "expected"),
    [
        (None, True, "净额"),
        (None, False, "总额"),
        ("false", True, "总额"),
        ("true", False, "净额"),
    ],
)
def test_review_uses_the_same_column_definition_as_retrieval(
    monkeypatch: MonkeyPatch,
    size: int,
    setting: str | None,
    certified: bool,
    expected: str,
) -> None:
    flag = "TEXT_TO_SQL_REACT_ATTRIBUTE_DESCRIPTIONS"
    if setting is None:
        monkeypatch.delenv(flag, raising=False)
    else:
        monkeypatch.setenv(flag, setting)

    class Schema:
        tables_df = pd.DataFrame({"id": [str(i) for i in range(size)]})

    column = {
        "name": "amount",
        "own_description": "总额",
        "own_description_certified": False,
        "description": "净额",
        "description_certified": certified,
    }
    table = {"database_name": "shop", "name": "entries", "columns": [column]}
    ctx = ToolContext(
        connectors=[], question="金额合计多少？", schemas={"shop": {"data": Schema()}}
    )
    ctx.seen_tables["0"] = catalog.with_column_descriptions(table)
    monkeypatch.setattr(scope_review, "fetch_tables_by_ids", lambda ids: [table])

    (reviewed,) = scope_review._review_tables(ctx, "shop")
    shown = ctx.seen_tables["0"]["columns"][0]
    assert reviewed["columns"][0] == shown
    assert shown["description"] == expected
    assert shown["description_certified"] == (certified and setting != "false")
    assert column["description"] == "净额"


@mark.parametrize("size", [1, 16, 17])
@mark.parametrize("setting", [None, "false", "true"])
def test_dual_certification_keeps_existing_inputs(
    monkeypatch: MonkeyPatch, size: int, setting: str | None
) -> None:
    if setting is None:
        monkeypatch.delenv("TEXT_TO_SQL_REACT_ATTRIBUTE_DESCRIPTIONS", raising=False)
    else:
        monkeypatch.setenv("TEXT_TO_SQL_REACT_ATTRIBUTE_DESCRIPTIONS", setting)

    class Schema:
        tables_df = pd.DataFrame({"id": [str(i) for i in range(size)]})

    column = {
        "name": "amount",
        "own_description": "Invoice amount.",
        "own_description_certified": True,
        "description": "Invoice amount. In CNY.",
        "description_certified": True,
    }
    table = {"database_name": "shop", "name": "invoices", "columns": [column]}
    ctx = ToolContext(
        connectors=[], question="Total?", schemas={"shop": {"data": Schema()}}
    )
    ctx.seen_tables["0"] = catalog.with_column_descriptions(table)
    monkeypatch.setattr(scope_review, "fetch_tables_by_ids", lambda ids: [table])

    (reviewed,) = scope_review._review_tables(ctx, "shop")
    initial = column["description"] if setting == "true" else column["own_description"]
    assert ctx.seen_tables["0"]["columns"][0]["description"] == initial
    assert reviewed["columns"][0]["description"] == (
        column["description"] if size <= 16 else initial
    )


@mark.parametrize(
    ("question", "sql"),
    [
        ("列出月度统计的代码和原值", "SELECT code, value FROM metrics"),
        (
            "List each period and its total",
            "SELECT period, amount FROM metrics ORDER BY period",
        ),
        (
            "Show the largest total and its code",
            "SELECT code, amount FROM metrics ORDER BY amount DESC LIMIT 1",
        ),
        (
            "Show totals by record",
            "SELECT DISTINCT name, amount + tax AS total FROM metrics",
        ),
        ("Show each total", "SELECT * FROM metrics"),
        ("查看统计明细", "SELECT m.* FROM metrics AS m"),
        (
            "List the running totals",
            "SELECT SUM(amount) OVER (ORDER BY period) AS total FROM metrics",
        ),
    ],
)
def test_detail_scope_review_keeps_original_query(
    monkeypatch: MonkeyPatch, question: str, sql: str
) -> None:
    ctx = ToolContext(connectors=[], question=question, interactive_clarification=True)
    ctx.seen_tables["1"] = {"database_name": "test", "name": "metrics"}
    monkeypatch.setattr(
        scope_review,
        "_review_tables",
        lambda *_: fail("Detail sent for counting-scope review"),
    )
    assert scope_review.review_counting_scope(ctx, parse_one(sql), "test") is None
    assert not ctx.scope_reviewed


def test_multiple_counts_still_allow_scope_planning(monkeypatch: MonkeyPatch) -> None:
    ctx = ToolContext(
        connectors=[],
        question="How many requests and completed requests?",
        interactive_clarification=True,
    )
    ctx.seen_tables["1"] = {"database_name": "test", "name": "requests"}
    statement = parse_one(
        "SELECT COUNT(*) AS total, COUNT(DISTINCT id) AS completed FROM requests"
    )
    correction = scope_review.ScopeCorrection(
        "Check the counts.", "SELECT COUNT(*) FROM requests"
    )
    monkeypatch.setattr(scope_review, "_plan_all_scopes", lambda *_: correction)
    assert scope_review.review_counting_scope(ctx, statement, "test") is correction
