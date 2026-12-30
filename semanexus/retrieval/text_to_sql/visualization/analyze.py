"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : analyze.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Orchestrate LLM chart recommendations → ResultChart specs (no image rendering)."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any

import pandas as pd
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from sqlglot import exp, parse_one
from sqlglot.errors import ParseError

from semanexus.retrieval.text_to_sql.visualization.chart_specs import (
    generate_chart_specs,
)
from semanexus.retrieval.text_to_sql.visualization.helpers import (
    parse_sql_response_to_dataframe,
)
from semanexus.retrieval.text_to_sql.visualization.prompts import (
    VISUALIZATION_DECISION_PROMPT,
    VISUALIZATION_PROMPT,
    ChartType,
    PlotRecommendation,
    VisualizationDecisionModel,
    VisualizationRecommendation,
)
from semanexus.utils.llm_invoke import safe_invoke_with_structured_output

logger = logging.getLogger(__name__)

_MAX_TABLE_TITLE_CHARS = 80


@dataclass(frozen=True)
class Visualization:
    """How an SQL result is shown: chart specs, or a table with an optional title."""

    charts: list[dict[str, Any]] | None = None
    table_title: str | None = None


def _clean_table_title(raw: str | None) -> str | None:
    """Collapse whitespace, drop quotes and a trailing period, and cap the length."""
    if not raw:
        return None
    title = " ".join(raw.split()).strip("\"'`*# ").rstrip(".")
    if not title:
        return None
    if len(title) > _MAX_TABLE_TITLE_CHARS:
        title = title[: _MAX_TABLE_TITLE_CHARS - 1].rstrip() + "…"
    return title


_EXPLICIT_CHARTS: tuple[tuple[ChartType, re.Pattern[str], str, str], ...] = (
    (
        "bar",
        re.compile(
            r"(?:画|绘制|生成|用|给我)(?:一[张幅]|个)?\s*柱状图|\b(?:draw|show|plot|create|make|as) (?:me )?(?:an? )?(?:vertical )?bar chart\b",
            re.IGNORECASE,
        ),
        "柱状图",
        "Bar chart",
    ),
    (
        "line",
        re.compile(
            r"(?:画|绘制|生成|用|给我)(?:一[张幅]|个)?\s*折线图|\b(?:draw|show|plot|create|make|as) (?:me )?(?:an? )?line chart\b",
            re.IGNORECASE,
        ),
        "折线图",
        "Line chart",
    ),
)
_NEGATED_CHART = re.compile(
    r"(?:不要|无需|不用|不必)\s*(?:画|绘制|生成|用)?\s*(?:柱状图|折线图)|"
    r"\b(?:no|without|do not|don't)\b[^.!?;]{0,40}\b(?:bar|line) chart\b",
    re.IGNORECASE,
)


def _explicit_chart(
    df: pd.DataFrame, question: str, sql: str, locale: str | None
) -> PlotRecommendation | None:
    """Use the returned category and measure without asking the model to infer axes."""
    if len(df.columns) != 2 or df.isna().any().any() or _NEGATED_CHART.search(question):
        return None
    matches = [
        (kind, chinese if locale == "zh-CN" else english)
        for kind, pattern, chinese, english in _EXPLICIT_CHARTS
        if pattern.search(question)
    ]
    if len(matches) != 1:
        return None
    measures = [
        col
        for col in df.columns
        if pd.api.types.is_numeric_dtype(df[col])
        and not pd.api.types.is_bool_dtype(df[col])
    ]
    if len(measures) == 2:
        try:
            statement = parse_one(sql)
        except (ParseError, ValueError):
            return None
        if not isinstance(statement, exp.Select):
            return None
        measures = [
            column.output_name
            for column in statement.expressions
            if column.output_name in df.columns and column.find(exp.AggFunc)
        ]
    if len(measures) != 1:
        return None
    (y,) = measures
    (x,) = (col for col in df.columns if col != y)
    if not df[x].is_unique:
        return None
    kind, title = matches[0]
    return PlotRecommendation(plot_type=kind, title=title, x=x, y=y)


def analyze_and_visualize(
    llm: BaseChatModel | None,
    question: str,
    sql: str,
    sql_response_from_db: Any,
    locale: str | None = None,
) -> Visualization:
    """Recommend charts for an SQL result and return ResultChart JSON specs.

    ``charts`` is ``None`` when visualization should be skipped (empty data, the
    complete result is more appropriate, LLM failure, etc.). When the model
    chooses the table, the same call names it in ``table_title``, so a table
    answer costs no extra model call. Never raises.
    """
    try:
        df = parse_sql_response_to_dataframe(sql_response_from_db)
        if df is None or df.empty:
            logger.info("analyze_and_visualize: no tabular data — skip")
            return Visualization()

        if requested := _explicit_chart(df, question, sql, locale):
            return Visualization(
                charts=generate_chart_specs(df, [requested], locale) or None
            )
        if llm is None:
            return Visualization()

        # Decide before building a chart: a detail/listing question often has a
        # numeric column, but charting that one measure would silently discard
        # the other fields the user asked to see.
        decision_messages = [
            SystemMessage(
                content="You are a data visualization expert."
                + {
                    "zh-CN": " Write table titles in Simplified Chinese.",
                    "en": " Write table titles in English.",
                }.get(locale, "")
            ),
            HumanMessage(
                content=VISUALIZATION_DECISION_PROMPT.format(
                    sql=sql,
                    question=question,
                    df_size=len(df),
                    df_columns=list(df.columns),
                ),
            ),
        ]
        decision = safe_invoke_with_structured_output(
            llm, decision_messages, VisualizationDecisionModel, attempts=1
        )
        if decision is None:
            logger.info("analyze_and_visualize: render decision failed — skip")
            return Visualization()
        if decision.render_as != "chart":
            logger.info("analyze_and_visualize: complete result table is preferable")
            return Visualization(table_title=_clean_table_title(decision.table_title))

        language_instruction = {
            "zh-CN": " Write the chart title in Simplified Chinese, preserving data values and column identifiers exactly.",
            "en": " Write the chart title in English, preserving data values and column identifiers exactly.",
        }.get(locale, "")
        viz_messages = [
            SystemMessage(
                content=f"You are a data visualization expert.{language_instruction}"
            ),
            HumanMessage(
                content=VISUALIZATION_PROMPT.format(
                    sql=sql,
                    question=question,
                    df_size=len(df),
                    df_columns=list(df.columns),
                ),
            ),
        ]
        recommendation = safe_invoke_with_structured_output(
            llm, viz_messages, VisualizationRecommendation, attempts=1
        )
        if recommendation is None or not recommendation.plots:
            logger.info("analyze_and_visualize: no plot recommendations — skip")
            return Visualization()

        # The prompt already tells the model to use "kpi" for a single-row
        # result, but it doesn't always comply — so the exact same one-row
        # result could come back as a KPI card one time and a one-bar chart
        # the next. Enforce it here instead of trusting the model every time,
        # so a single-row result renders identically on every run.
        if len(df) == 1:
            for plot in recommendation.plots:
                plot.plot_type = "kpi"

        specs = generate_chart_specs(df, recommendation.plots, locale)
        if not specs:
            logger.info("analyze_and_visualize: no valid chart specs built — skip")
            return Visualization()
        # One primary chart only (avoid bar+line duplicates for the same data).
        return Visualization(charts=specs[:1])
    except Exception as exc:  # noqa: BLE001 — soft-fail the whole viz step
        logger.error("analyze_and_visualize failed: %s", exc)
        return Visualization()
