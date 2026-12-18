"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : follow_up.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Resolve contextual chat follow-ups before the text-to-SQL graph runs."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

from semanexus.retrieval.text_to_sql.models import FollowUpResolutionModel
from semanexus.retrieval.text_to_sql.prompts import (
    create_follow_up_resolution_prompt,
)
from semanexus.utils.llm_invoke import invoke_with_structured_output

logger = logging.getLogger(__name__)


def _format_history(
    history: Sequence[Mapping[str, str | None]], locale: str | None = None
) -> str:
    blocks: list[str] = []
    turn_label, user_label, assistant_label, sql_label = (
        ("第 {index} 轮", "用户：", "助手：", "最终 SQL：")
        if locale == "zh-CN"
        else ("Turn {index}", "User: ", "Assistant: ", "Final SQL: ")
    )
    for index, turn in enumerate(history, start=1):
        sql = (turn.get("sql_code") or "").strip()
        block = (
            f"{turn_label.format(index=index)}\n"
            f"{user_label}{(turn.get('question') or '').strip()}\n"
            f"{assistant_label}{(turn.get('response') or '').strip()}"
        )
        if sql:
            block += f"\n{sql_label}{sql}"
        blocks.append(block)
    return "\n\n".join(blocks)


_BOUNDARY_EXCLUSION = re.compile(
    r"(?:不包含|不包括|不含|排除|excluding|exclude|without)\s*(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
_ABOVE = re.compile(
    r"不低于|不少于|不小于|(?<!不)(?:超过|大于|高于)|以上|"
    r"(?<!not )above|(?<!not )over|(?<!not )greater than|at least|"
    r"not (?:below|less than)|[>≥]",
    re.IGNORECASE,
)
_BELOW = re.compile(
    r"不超过|不高于|不大于|(?<!不)(?:小于|低于|少于)|以下|"
    r"(?<!not )below|(?<!not )under|(?<!not )less than|at most|"
    r"not (?:above|greater than)|[<≤]",
    re.IGNORECASE,
)


def _comparison_direction(text: str) -> int:
    """Return a direction only when the text is unambiguous."""
    above, below = bool(_ABOVE.search(text)), bool(_BELOW.search(text))
    return (1 if above else -1) if above != below else 0


def _reverses_excluded_boundary(
    *, question: str, standalone: str, previous: Sequence[str]
) -> bool:
    """Discard a draft that flips a boundary-only follow-up's direction."""
    boundary = _BOUNDARY_EXCLUSION.search(question)
    if not boundary or _comparison_direction(question):
        return False
    number = re.escape(boundary.group(1))
    exact_number = re.compile(rf"(?<![\d.]){number}(?![\d.])")
    if not exact_number.search(standalone):
        return False
    draft_direction = _comparison_direction(standalone)
    if not draft_direction:
        return False
    for prior in reversed(previous):
        if exact_number.search(prior) and (direction := _comparison_direction(prior)):
            return direction != draft_direction
    return False


def _with_recent_questions(
    *,
    question: str,
    standalone: str,
    history: Sequence[Mapping[str, str | None]],
    locale: str | None = None,
) -> str:
    """Keep original user intent available when a follow-up rewrite drops it.

    Prior questions are context, not additional requests. The current follow-up
    takes precedence when it explicitly changes a prior filter or output.
    Assistant answers and SQL are omitted because either may be wrong.
    """
    previous = [
        (turn.get("question") or "").strip()
        for turn in history[-3:]
        if (turn.get("question") or "").strip()
    ]
    if not previous:
        return standalone
    prior = "\n".join(f"- {item}" for item in previous)
    if _reverses_excluded_boundary(
        question=question, standalone=standalone, previous=previous
    ):
        standalone = (
            "改写稿颠倒了原来的比较方向，已省略。"
            if locale == "zh-CN"
            else "Omitted because it reversed the previous comparison direction."
        )
    if locale == "zh-CN":
        return (
            "用先前的用户问题理解最新追问。先前的问题只提供语境。"
            "保留原有统计对象、筛选条件、阈值和输出要求，以最新明确调整为准。"
            "排除边界只改变是否包含边界，不改变比较方向。改写稿可能遗漏或误述约束。\n\n"
            f"改写稿：{standalone}\n\n"
            f"先前的用户问题：\n{prior}\n\n"
            f"最新追问：{question}"
        )
    return (
        "Interpret the latest follow-up using the earlier user questions as "
        "context, not as separate requests. Preserve their population, filters, "
        "thresholds and requested output unless the latest follow-up explicitly "
        "changes them; the latest user instruction takes precedence. Excluding "
        "a boundary changes inclusiveness, not the comparison direction. "
        "The draft rewrite can omit or misstate constraints.\n\n"
        f"DRAFT REWRITE: {standalone}\n\n"
        f"EARLIER USER QUESTIONS:\n{prior}\n\n"
        f"LATEST FOLLOW-UP: {question}"
    )


def resolve_follow_up(
    *,
    question: str,
    history: Sequence[Mapping[str, str | None]],
    llm: BaseChatModel | None,
    locale: str | None = None,
) -> tuple[bool, str]:
    """Return ``(is_follow_up, processing_question)`` with safe fallback."""

    if not history or llm is None:
        return False, question

    prompt = create_follow_up_resolution_prompt(
        question=question,
        conversation_history=_format_history(history, locale),
        locale=locale,
    )
    try:
        result = invoke_with_structured_output(
            llm, [HumanMessage(content=prompt)], FollowUpResolutionModel
        )
    except Exception:  # noqa: BLE001 — context is optional; chat must still run
        logger.exception("Follow-up resolution failed; using original question")
        return False, question

    if result is None:
        logger.warning("Follow-up resolution returned no result")
        return False, question

    standalone = result.standalone_question.strip()
    if not result.is_follow_up:
        # Enforce the contract locally instead of allowing an independent
        # question to be silently changed by the model.
        return False, question
    return True, _with_recent_questions(
        question=question,
        standalone=standalone or question,
        history=history,
        locale=locale,
    )


__all__ = ["resolve_follow_up"]
