"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_visualization_analyze.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Visualization orchestration preserves detail results instead of charting one facet."""

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel
from pytest import MonkeyPatch

from semanexus.retrieval.text_to_sql.visualization import analyze
from semanexus.retrieval.text_to_sql.visualization.prompts import (
    PlotRecommendation,
    VisualizationDecisionModel,
    VisualizationRecommendation,
)


def test_detail_listing_uses_complete_table(monkeypatch: MonkeyPatch) -> None:
    question = "Give me specifications of all AWS clusters we collect telemetry from"
    sql = "SELECT name, location, gpu_technology, gpu_count FROM cluster_passport"
    response = (
        '[{"name":"cluster-a","location":"us-west","gpu_technology":"H100",'
        '"gpu_count":64}]'
    )
    calls: list[type[BaseModel]] = []

    def invoke(
        _llm: object,
        messages: list[BaseMessage],
        schema: type[BaseModel],
        *,
        attempts: int,
    ) -> BaseModel:
        assert attempts == 1
        calls.append(schema)
        prompt = next(
            message.content for message in messages if isinstance(message, HumanMessage)
        )
        assert question in prompt
        assert sql in prompt
        assert "gpu_technology" in prompt
        assert "gpu_count" in prompt
        return VisualizationDecisionModel(render_as="table")

    monkeypatch.setattr(analyze, "safe_invoke_with_structured_output", invoke)

    result = analyze.analyze_and_visualize(object(), question, sql, response)

    assert result.charts is None
    assert calls == [VisualizationDecisionModel]


def test_missing_render_decision_skips_chart_generation(
    monkeypatch: MonkeyPatch,
) -> None:
    calls: list[type[BaseModel]] = []

    def invoke(
        _llm: object,
        _messages: list[BaseMessage],
        schema: type[BaseModel],
        *,
        attempts: int,
    ) -> None:
        assert attempts == 1
        calls.append(schema)
        return None

    monkeypatch.setattr(analyze, "safe_invoke_with_structured_output", invoke)

    result = analyze.analyze_and_visualize(
        object(),
        "Give me specifications of all AWS clusters",
        "SELECT name, location, gpu_count FROM cluster_passport",
        '[{"name":"a","location":"us-west","gpu_count":64}]',
    )

    assert result.charts is None
    assert result.table_title is None
    assert calls == [VisualizationDecisionModel]


def test_comparison_continues_to_chart_generation(monkeypatch: MonkeyPatch) -> None:
    responses = iter(
        [
            VisualizationDecisionModel(render_as="chart"),
            VisualizationRecommendation(
                plots=[
                    PlotRecommendation(
                        plot_type="bar",
                        title="GPU Count by Cluster",
                        x="name",
                        y="gpu_count",
                    )
                ]
            ),
        ]
    )
    schemas: list[type[BaseModel]] = []

    def invoke(
        _llm: object,
        _messages: list[BaseMessage],
        schema: type[BaseModel],
        *,
        attempts: int,
    ) -> BaseModel:
        assert attempts == 1
        schemas.append(schema)
        return next(responses)

    monkeypatch.setattr(analyze, "safe_invoke_with_structured_output", invoke)

    charts = analyze.analyze_and_visualize(
        object(),
        "Compare GPU counts across AWS clusters",
        "SELECT name, gpu_count FROM cluster_passport",
        '[{"name":"a","gpu_count":64},{"name":"b","gpu_count":128}]',
    ).charts

    assert charts is not None
    assert charts[0]["x"]["key"] == "name"
    assert charts[0]["series"][0]["key"] == "gpu_count"
    assert schemas == [VisualizationDecisionModel, VisualizationRecommendation]


def test_chart_title_prompt_uses_locale_without_changing_data(
    monkeypatch: MonkeyPatch,
) -> None:
    captured: list[list[BaseMessage]] = []
    responses = iter(
        [
            VisualizationDecisionModel(render_as="chart"),
            VisualizationRecommendation(
                plots=[
                    PlotRecommendation(
                        plot_type="bar", title="销量", x="name", y="count"
                    )
                ]
            ),
        ]
    )

    def invoke(
        _llm: object,
        messages: list[BaseMessage],
        _schema: type[BaseModel],
        *,
        attempts: int,
    ) -> BaseModel:
        assert attempts == 1
        captured.append(messages)
        return next(responses)

    monkeypatch.setattr(analyze, "safe_invoke_with_structured_output", invoke)
    result = analyze.analyze_and_visualize(
        object(),
        "销量",
        "SELECT name, count FROM orders",
        '[{"name":"A","count":3}]',
        locale="zh-CN",
    )

    system = next(
        message for message in captured[1] if isinstance(message, SystemMessage)
    )
    assert "Simplified Chinese" in system.content
    assert result is not None
    assert result.charts and result.charts[0]["title"] == "销量"


def test_explicit_chart_uses_sql_rows_without_a_model() -> None:
    charts = analyze.analyze_and_visualize(
        None,
        "统计各年的记录数，请画柱状图。",
        "SELECT COUNT(*) AS n, year FROM records GROUP BY year ORDER BY year",
        '[{"n":1,"year":2023},{"n":12,"year":2024}]',
        locale="zh-CN",
    )
    assert charts is not None
    assert charts.charts and charts.charts[0]["type"] == "bar"
    assert charts.charts and charts.charts[0]["title"] == "柱状图"
    assert charts.charts and charts.charts[0]["data"] == [
        {"year": 2023, "n": 1},
        {"year": 2024, "n": 12},
    ]


def test_explicit_chart_does_not_aggregate_duplicate_categories() -> None:
    sql = "SELECT year, n FROM reports"
    assert (
        analyze.analyze_and_visualize(
            None,
            "Show a line chart.",
            sql,
            '[{"year":2023,"n":1},{"year":2023,"n":12}]',
            locale="en",
        ).charts
        is None
    )


def test_table_title_comes_from_the_render_decision(
    monkeypatch: MonkeyPatch,
) -> None:
    calls: list[type[BaseModel]] = []

    def invoke(
        _llm: object,
        _messages: list[BaseMessage],
        schema: type[BaseModel],
        *,
        attempts: int,
    ) -> BaseModel:
        calls.append(schema)
        return VisualizationDecisionModel(
            render_as="table",
            table_title='  "Top 20  recent invoices with customers."  ',
        )

    monkeypatch.setattr(analyze, "safe_invoke_with_structured_output", invoke)

    result = analyze.analyze_and_visualize(
        object(), "q", "SELECT 1", '[{"invoiceid":1,"amount":2}]'
    )

    assert result.charts is None
    assert result.table_title == "Top 20 recent invoices with customers"
    assert calls == [VisualizationDecisionModel]
