# @Time    : 2026/12/03
# @Author  : zhanglp8181
# @File    : test_react_answer_synthesis.py
# @Software: PyCharm
# SPDX-License-Identifier: Apache-2.0

"""Post-execution business-answer synthesis (#252)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from semanexus.retrieval.text_to_sql.react import answer_synthesis


@pytest.fixture(autouse=True)
def _synthesis_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """Synthesis is off by default; these tests exercise it switched on."""
    monkeypatch.setenv("TEXT_TO_SQL_REACT_ANSWER_SYNTHESIS", "true")


class StructuredLLM:
    """Only the capability gate matters; invocation is patched in these tests."""

    def with_structured_output(self, *args: object, **kwargs: object) -> object:
        del args, kwargs
        return object()


def test_scalar_answer_is_synthesized_from_executed_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = {}

    def invoke(llm: object, messages: list[object], schema: object) -> object:
        seen["llm"] = llm
        seen["messages"] = messages
        seen["schema"] = schema
        return answer_synthesis.GroundedAnswer(
            response="Kestrel shipped 17,999 ASNs and 9,550,743 units."
        )

    monkeypatch.setattr(answer_synthesis, "invoke_with_structured_output", invoke)
    llm = StructuredLLM()

    response = answer_synthesis.synthesize_answer(
        llm,
        question="How many ASNs and units did Kestrel ship?",
        sql="SELECT 1",
        draft="Kestrel shipped 1 ASN and 587 units.",
        assumptions="Exact company match.",
        result=['[{"asn_count":17999,"total_units":9550743}]'],
    )

    assert response == "Kestrel shipped 17,999 ASNs and 9,550,743 units."
    payload = json.loads(seen["messages"][1].content)
    assert payload["executed_result"]["rows"] == [
        {"asn_count": 17999, "total_units": 9550743}
    ]
    assert payload["executed_result"]["rows_complete"] is True
    assert "earlier_draft" not in payload


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        (["[]"], "The executed query returned no matching rows."),
        (
            ['[{"actual":null,"projected":12}]'],
            "The executed result is: actual = NULL, projected = 12.",
        ),
        (
            ['[{"year":2025,"value":2},{"year":2026,"value":3}]'],
            "The executed query returned 2 rows:\n"
            "- year = 2025, value = 2\n"
            "- year = 2026, value = 3",
        ),
    ],
)
def test_empty_null_and_multirow_results_have_grounded_fallbacks(
    result: list[str], expected: str
) -> None:
    response = answer_synthesis.synthesize_answer(
        SimpleNamespace(),
        question="q",
        sql="SELECT 1",
        draft="Stale prose with 200.",
        assumptions="",
        result=result,
    )

    assert response == expected


def test_multirow_synthesis_preserves_keyed_row_parity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows = [
        {"alternative": "A", "actual": 10, "projected": 12, "status": "committed"},
        {"alternative": "B", "actual": 8, "projected": 15, "status": "advisory"},
    ]
    answer = (
        "A is committed at 10 actual versus 12 projected (-2); "
        "B is advisory at 8 actual versus 15 projected (-7)."
    )
    monkeypatch.setattr(
        answer_synthesis,
        "invoke_with_structured_output",
        lambda *_a, **_k: answer_synthesis.GroundedAnswer(response=answer),
    )

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="Compare alternatives.",
        sql="SELECT alternative, actual, projected, status FROM alternatives",
        draft="A is best.",
        assumptions="",
        result=[json.dumps(rows)],
        semantic_metadata={"reviewer_status": "reviewed"},
    )

    assert response == answer


def test_failed_synthesis_never_returns_the_stale_draft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        answer_synthesis, "invoke_with_structured_output", lambda *_a, **_k: None
    )

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="How many orders matched?",
        sql="SELECT COUNT(*) AS count FROM orders",
        draft="200 orders matched.",
        assumptions="",
        result=['[{"count":2}]'],
    )

    assert response == "The executed result is: count = 2."


@pytest.mark.parametrize("value", [None, "", "false", "0"])
def test_synthesis_is_off_unless_switched_on(
    monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv("TEXT_TO_SQL_REACT_ANSWER_SYNTHESIS")
    else:
        monkeypatch.setenv("TEXT_TO_SQL_REACT_ANSWER_SYNTHESIS", value)

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="q",
        sql="SELECT 1",
        draft="Original draft.",
        assumptions="",
        result=['[{"value":1}]'],
    )

    assert response == "Original draft."


def _scripted(monkeypatch: pytest.MonkeyPatch, *answers: str | None) -> list[list]:
    """Make each synthesis call return the next scripted answer."""
    calls: list[list] = []
    queue = list(answers)

    def invoke(llm: object, messages: list[object], schema: object) -> object:
        del llm, schema
        calls.append(list(messages))
        text = queue.pop(0)
        return None if text is None else answer_synthesis.GroundedAnswer(response=text)

    monkeypatch.setattr(answer_synthesis, "invoke_with_structured_output", invoke)
    return calls


def test_chinese_synthesis_checks_wrong_figures_and_keeps_fallback_localized(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(monkeypatch, "净收入为8万元。", None)
    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="本月净收入是多少？",
        sql="SELECT SUM(net) AS net FROM orders",
        draft="按订单计算净收入。",
        assumptions="",
        result=['[{"net":50000}]'],
        locale="zh-CN",
    )
    assert "Simplified Chinese" in calls[0][0].content
    assert "8万" in calls[1][-1].content
    assert response == "查询结果为 net = 50000。"


def test_grouped_amounts_keep_their_literal_labels_when_answers_switch_language(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    corrected = "North 为 10 万元，South 为 5 万元。"
    calls = _scripted(monkeypatch, "华北为10万元，华南为5万元。", corrected)
    answer = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="各地区净收入是多少万元？",
        sql="SELECT region, SUM(net) / 10000 AS revenue FROM orders GROUP BY region",
        draft="按地区统计。",
        assumptions="",
        result=['[{"region":"North","revenue":10},{"region":"South","revenue":5}]'],
        locale="zh-CN",
    )
    assert answer == corrected
    assert '"North", "South"' in calls[1][-1].content


def test_a_combined_total_does_not_have_to_name_every_group(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    total = "The combined amount is 150,000 yuan."
    calls = _scripted(monkeypatch, total)
    answer = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="What is the combined amount?",
        sql="SELECT region, SUM(net) AS revenue FROM orders GROUP BY region",
        draft="Summing the groups.",
        assumptions="",
        result=[
            '[{"region":"North","revenue":100000},{"region":"South","revenue":50000}]'
        ],
    )
    assert answer == total
    assert len(calls) == 1


def _backorders() -> list[str]:
    rows = [
        {"year": 2013, "customers": 583},
        {"year": 2014, "customers": 612},
        {"year": 2015, "customers": 634},
        {"year": 2016, "customers": 512},
    ]
    return [json.dumps(rows)]


def test_untraceable_numbers_send_the_answer_back_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(
        monkeypatch,
        "2013 had 1,872 customers and 2014 had 2,174.",
        "2013 had 583 customers and 2014 had 612.",
    )

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="How many customers had backorders by year?",
        sql="SELECT year, customers FROM backorders",
        draft="stale",
        assumptions="",
        result=_backorders(),
    )

    assert response == "2013 had 583 customers and 2014 had 612."
    assert len(calls) == 2
    feedback = calls[1][-1].content
    assert "1,872" in feedback and "2,174" in feedback
    assert "neither contain nor add up to" in feedback
    assert "583" not in feedback  # the rows are already in the first message


def test_a_rewrite_that_is_still_ungrounded_falls_back_to_the_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(monkeypatch, "There were 1,872.", "There were 2,488.")

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="How many customers had backorders by year?",
        sql="SELECT year, customers FROM backorders",
        draft="stale",
        assumptions="",
        result=_backorders(),
    )

    assert len(calls) == 2  # one bounce, never more
    assert "1,872" not in response and "2,488" not in response
    assert "- year = 2013, customers = 583" in response
    assert "- year = 2016, customers = 512" in response


def test_a_failed_rewrite_falls_back_to_the_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _scripted(monkeypatch, "200 orders matched.", None)

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="How many orders matched?",
        sql="SELECT COUNT(*) AS count FROM orders",
        draft="200 orders matched.",
        assumptions="",
        result=['[{"count":2}]'],
    )

    assert response == "The executed result is: count = 2."


def test_a_synthesized_placeholder_falls_back_to_the_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A model that answers "..." with complete rows states nothing:
    # the rows-only answer is used, as when synthesis fails — otherwise
    # the ellipsis reaches the user, and a conflict note appended
    # later would make the combined string pass validation.
    _scripted(monkeypatch, "...")

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="What is the share?",
        sql="SELECT 5.0 / 60 AS share",
        draft="",
        assumptions="",
        result=['[{"share": 0.083333333333}]'],
    )

    assert response == "The executed result is: share = 0.083333333333."


def test_a_grounded_answer_is_not_sent_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(monkeypatch, "Backorders fell from 583 to 512 (-71).")

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="How many customers had backorders by year?",
        sql="SELECT year, customers FROM backorders",
        draft="stale",
        assumptions="",
        result=_backorders(),
    )

    assert response == "Backorders fell from 583 to 512 (-71)."
    assert len(calls) == 1


def test_alternative_comparison_checks_differences_and_percentages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows = [
        {"alternative": "A", "actual": 200.0, "projected": 250.0, "status": "advisory"},
        {
            "alternative": "B",
            "actual": 180.0,
            "projected": 150.0,
            "status": "committed",
        },
    ]
    answer = (
        "A (advisory) is 50 below projection, -20.0%; "
        "B (committed) is 30 above projection, +20%. "
        "Combined actual is 380."
    )
    calls = _scripted(monkeypatch, answer)

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="Compare the alternatives.",
        sql="SELECT alternative, actual, projected, status FROM alternatives",
        draft="stale",
        assumptions="",
        result=[json.dumps(rows)],
        semantic_metadata={"reviewer_status": "required"},
    )

    assert response == answer
    assert len(calls) == 1
    payload = json.loads(calls[0][1].content)
    assert payload["executed_result"]["rows"] == rows
    assert payload["reviewed_semantic_metadata"] == {"reviewer_status": "required"}


def test_an_incomplete_result_skips_the_model_and_keeps_the_draft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(monkeypatch, "should not be used")

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="q",
        sql="SELECT 1",
        draft="stale 999",
        assumptions="",
        result=['[{"id":1},{"id":2}]'],
        sliced=True,
    )

    assert calls == []
    assert response.startswith("stale 999\n\n")
    assert response.endswith(answer_synthesis._SLICED_NOTICE)


def test_an_incomplete_result_without_a_draft_lists_the_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(monkeypatch, "should not be used")

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="q",
        sql="SELECT 1",
        draft="  ",
        assumptions="",
        result=['[{"id":1},{"id":2}]'],
        sliced=True,
    )

    assert calls == []
    assert response.startswith("Only part of the result is available.")
    assert "- id = 1" in response


def test_an_oversized_result_is_not_sent_as_if_complete(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(monkeypatch, "should not be used")
    rows = [{"id": i, "note": "x" * 1_000} for i in range(60)]

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="q",
        sql="SELECT * FROM t",
        draft="stale",
        assumptions="",
        result=[json.dumps(rows)],
    )

    assert calls == []
    assert response == "stale"


def test_a_long_result_fallback_shows_a_bounded_preview() -> None:
    rows = [{"id": i} for i in range(25)]

    response = answer_synthesis.synthesize_answer(
        SimpleNamespace(),
        question="q",
        sql="SELECT id FROM t",
        draft="stale",
        assumptions="",
        result=[json.dumps(rows)],
    )

    assert response.startswith("The executed query returned 25 rows. The first 10 are:")
    assert "- id = 9" in response and "- id = 10" not in response
    assert "source of truth for the full set" in response


def test_a_query_accepted_without_running_is_not_reported_as_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # ``submit`` accepts a query unrun, with result ``[]``, once the budget is
    # spent. A query that ran and matched nothing returns ``["[]"]`` instead.
    calls = _scripted(monkeypatch, "should not be used")

    unrun = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="q",
        sql="SELECT 1",
        draft="Revenue is probably high.",
        assumptions="",
        result=[],
    )
    no_draft = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="q",
        sql="SELECT 1",
        draft="",
        assumptions="",
        result=[],
    )

    assert calls == []
    assert unrun == "Revenue is probably high."
    assert "no matching rows" not in no_draft
    assert "without being run" in no_draft


def test_one_row_too_big_to_send_whole_is_not_a_complete_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    limit = answer_synthesis._MAX_SYNTHESIS_INPUT_CHARS
    calls = _scripted(monkeypatch, "should not be used")
    row = {"id": 7, "blob": "x" * (limit + 1)}

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="q",
        sql="SELECT * FROM t",
        draft="stale",
        assumptions="",
        result=[json.dumps([row])],
    )

    assert calls == []
    assert response == "stale"


def test_a_result_that_exactly_fits_is_sent_whole(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    limit = answer_synthesis._MAX_SYNTHESIS_INPUT_CHARS
    calls = _scripted(monkeypatch, "There is 1 row.")
    # json.dumps of ``[row]`` costs ``2 + len(row) + 1`` in the size budget.
    filler = limit - len(json.dumps({"n": 1, "pad": ""})) - 3
    row = {"n": 1, "pad": "x" * filler}
    assert len(json.dumps(row)) + 3 == limit

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="q",
        sql="SELECT n FROM t",
        draft="stale",
        assumptions="",
        result=[json.dumps([row])],
    )

    assert response == "There is 1 row."
    payload = json.loads(calls[0][1].content)
    assert payload["executed_result"]["rows_complete"] is True


def test_the_prompt_carries_reviewed_metadata_and_analysis_provenance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(monkeypatch, "Revenue is 160.")
    analyses = [
        {"id": "a1", "name": "Active revenue", "fingerprint": "f", "stage": "executed"}
    ]
    tables = [
        {
            "database_name": "shop",
            "schema_name": "main",
            "name": "orders",
            "description": "One row per order.",
            "columns": [
                {"name": "total", "description": "Order value in USD."},
                {"name": "internal_note", "description": "Never used here."},
            ],
        }
    ]

    answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="Revenue?",
        sql="SELECT SUM(total) AS revenue FROM orders",
        draft="stale",
        assumptions="",
        result=['[{"revenue":160}]'],
        semantic_metadata={
            "relevant_tables": tables,
            "custom_analyses_used": analyses,
        },
    )

    metadata = json.loads(calls[0][1].content)["reviewed_semantic_metadata"]
    assert metadata["custom_analyses_used"] == analyses
    (table,) = metadata["relevant_tables"]
    assert table["name"] == "orders" and table["description"] == "One row per order."
    assert table["columns_used"] == [
        {"name": "total", "description": "Order value in USD."}
    ]


def test_a_large_table_list_does_not_cut_off_the_analyses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(monkeypatch, "Revenue is 160.")
    tables = [
        {"name": f"t{i}", "description": "d" * 300, "columns": []} for i in range(200)
    ]
    analyses = [{"id": "a1", "name": "Active revenue", "stage": "executed"}]

    answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="Revenue?",
        sql="SELECT 1",
        draft="stale",
        assumptions="",
        result=['[{"revenue":160}]'],
        semantic_metadata={"relevant_tables": tables, "custom_analyses_used": analyses},
    )

    metadata = json.loads(calls[0][1].content)["reviewed_semantic_metadata"]
    assert metadata["relevant_tables"]["truncated"] is True
    assert metadata["custom_analyses_used"] == analyses


def test_a_figure_quoted_from_the_assumptions_goes_back_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _scripted(
        monkeypatch,
        "583 in 2013, 612 in 2014. By the flag it would be 625 and 640.",
        "583 in 2013 and 612 in 2014.",
    )

    response = answer_synthesis.synthesize_answer(
        StructuredLLM(),
        question="How many customers had backorders by year?",
        sql="SELECT year, customers FROM backorders",
        draft="stale",
        assumptions="By the flag it would be 625 and 640.",
        result=_backorders(),
    )

    assert response == "583 in 2013 and 612 in 2014."
    assert len(calls) == 2
    assert "625" in calls[1][-1].content and "640" in calls[1][-1].content
    assert "never quote a figure" in calls[0][0].content.lower()


def test_each_path_logs_its_outcome(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _scripted(monkeypatch, "There are 2 rows.")

    with caplog.at_level("INFO", logger=answer_synthesis.logger.name):
        answer_synthesis.synthesize_answer(
            StructuredLLM(),
            question="q",
            sql="SELECT 1",
            draft="d",
            assumptions="",
            result=['[{"id":1},{"id":2}]'],
        )
        answer_synthesis.synthesize_answer(
            StructuredLLM(),
            question="q",
            sql="SELECT 1",
            draft="d",
            assumptions="",
            result=['[{"id":1}]'],
            sliced=True,
        )

    assert "answer_synthesis outcome=synthesized rows=2" in caplog.text
    assert "answer_synthesis outcome=incomplete_result_draft_kept rows=1" in caplog.text


def test_scalar_calculation_that_only_describes_sql_reports_actual_values() -> None:
    from semanexus.retrieval.text_to_sql.react.answer_synthesis import (
        report_calculation_values,
    )

    rows = ['[{"order_count":3,"total_amount":350.0}]']
    draft = "The query counts orders and sums their amounts."
    assert (
        report_calculation_values(draft, rows, sliced=False, locale="en")
        == "The executed result is: order_count = 3, total_amount = 350."
    )
    assert report_calculation_values(draft, rows, sliced=True, locale="en") == draft
    chinese = "共 3 笔，合计 350。"
    assert (
        report_calculation_values(chinese, rows, sliced=False, locale="zh-CN")
        == chinese
    )


def test_scalar_currency_claim_requires_evidence() -> None:
    from semanexus.retrieval.text_to_sql.react.answer_synthesis import (
        report_calculation_values,
    )

    rows = ['[{"total":350}]']
    kwargs = {"sliced": False, "locale": "zh-CN", "sql": "SELECT sum(amount) AS total"}
    assert (
        report_calculation_values("合计 350 元。", rows, **kwargs)
        == "查询结果为 total = 350。"
    )
    metadata = {
        "relevant_tables": [
            {"columns": [{"name": "amount", "description": "Amount in CNY."}]}
        ]
    }
    assert (
        report_calculation_values(
            "合计 350 元。", rows, semantic_metadata=metadata, **kwargs
        )
        == "合计 350 元。"
    )
    assert (
        report_calculation_values(
            "合计 350 美元。", rows, semantic_metadata=metadata, **kwargs
        )
        == "查询结果为 total = 350。"
    )


@pytest.mark.parametrize(
    ("locale", "heading"),
    [("zh-CN", "查询结果共 2 组。"), ("en", "The query returned 2 groups:")],
)
def test_short_grouped_counts_are_grounded_without_another_model_call(
    locale: str, heading: str
) -> None:
    sql = "SELECT shift, COUNT(*) AS employees FROM shifts GROUP BY shift"
    rows = ['[{"shift":"Morning","employees":10},{"shift":"Evening","employees":4}]']
    response = answer_synthesis.report_calculation_values(
        "It groups the employees by shift.", rows, sliced=False, locale=locale, sql=sql
    )
    assert response == (
        f"{heading}\n- shift = Morning, employees = 10\n- shift = Evening, employees = 4"
    )


@pytest.mark.parametrize(
    ("sliced", "sql", "rows"),
    [
        (
            True,
            "SELECT shift, COUNT(*) AS n FROM shifts GROUP BY shift",
            [{"shift": "A", "n": 2}],
        ),
        (
            False,
            "SELECT shift, COUNT(*) AS n FROM shifts GROUP BY shift LIMIT 1",
            [{"shift": "A", "n": 2}],
        ),
        (False, "SELECT shift, n FROM shifts", [{"shift": "A", "n": 2}]),
        (
            False,
            "SELECT shift, COUNT(*) AS n FROM shifts GROUP BY shift",
            [{"shift": "A", "n": 2}] * 2,
        ),
        (
            False,
            "SELECT shift, COUNT(*) AS n FROM shifts GROUP BY shift",
            [{"shift": None, "n": 0}],
        ),
    ],
)
def test_partial_ambiguous_or_nonaggregate_rows_keep_the_existing_answer(
    sliced: bool, sql: str, rows: list[dict]
) -> None:
    draft = "Existing answer."
    assert (
        answer_synthesis.report_calculation_values(
            draft, [rows], sliced=sliced, locale="en", sql=sql
        )
        == draft
    )


@pytest.mark.parametrize("locale", ["zh-CN", "en"])
def test_year_extracted_as_a_float_still_formats_each_group(locale: str) -> None:
    sql = (
        "SELECT EXTRACT(YEAR FROM report_month) AS year, COUNT(*) AS months "
        "FROM subscriber_metrics GROUP BY EXTRACT(YEAR FROM report_month)"
    )
    rows = ['[{"year":2023.0,"months":1},{"year":2024.0,"months":12}]']
    result = answer_synthesis.report_calculation_values(
        "Description of the query.",
        rows,
        sliced=False,
        locale=locale,
        sql=sql,
        dialect="postgres",
    )
    assert "year = 2023, months = 1" in result
    assert "year = 2024, months = 12" in result


@pytest.mark.parametrize("locale", ["zh-CN", "en"])
def test_compact_answer_includes_omitted_calculation_values(locale: str) -> None:
    formatted = answer_synthesis.report_calculation_values(
        "2024 年的结果为 134。" if locale == "zh-CN" else "The 2024 result was 134.",
        ['[{"year":2024,"total":134},{"year":2025,"total":237}]'],
        sliced=False,
        locale=locale,
        sql="SELECT year, SUM(amount) AS total FROM orders GROUP BY year",
    )

    assert "year = 2024, total = 134" in formatted
    assert "year = 2025, total = 237" in formatted


@pytest.mark.parametrize(
    ("sql", "rows", "expected"),
    [
        (
            "SELECT year, ROUND(amount / NULLIF(units, 0), 2) AS rate FROM invoices",
            [{"year": 2024, "rate": 17.31}, {"year": 2025, "rate": 26.75}],
            "year = 2025, rate = 26.75",
        ),
        (
            "SELECT 'Retail' AS metric, total FROM retail "
            "UNION ALL SELECT 'Online', total FROM online",
            [{"metric": "Retail", "total": 104}, {"metric": "Online", "total": 237}],
            "metric = Online, total = 237",
        ),
    ],
)
def test_short_arithmetic_and_labelled_measure_results_report_values(
    sql: str, rows: list[dict], expected: str
) -> None:
    result = answer_synthesis.report_calculation_values(
        "The query retrieves the requested measures.",
        [rows],
        sliced=False,
        locale="en",
        sql=sql,
    )
    assert expected in result
