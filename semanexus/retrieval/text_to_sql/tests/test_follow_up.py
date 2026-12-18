"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_follow_up.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Tests for bounded conversational follow-up resolution."""

from types import SimpleNamespace

from pytest import MonkeyPatch

from semanexus.retrieval.text_to_sql import follow_up

_HISTORY = [
    {
        "question": "Show revenue for July",
        "response": "Revenue is aggregated by month.",
        "sql_code": "SELECT SUM(revenue) FROM sales WHERE month = 'July'",
    }
]


def test_no_history_skips_the_llm(monkeypatch: MonkeyPatch) -> None:
    def fail_if_called(*args, **kwargs):
        raise AssertionError("resolver should not be invoked")

    monkeypatch.setattr(follow_up, "invoke_with_structured_output", fail_if_called)

    assert follow_up.resolve_follow_up(
        question="Show revenue", history=[], llm=object()
    ) == (False, "Show revenue")


def test_independent_question_is_never_rewritten(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(
        follow_up,
        "invoke_with_structured_output",
        lambda *args, **kwargs: SimpleNamespace(
            is_follow_up=False,
            standalone_question="A model-mutated question",
        ),
    )

    assert follow_up.resolve_follow_up(
        question="Count customers", history=_HISTORY, llm=object()
    ) == (False, "Count customers")


def test_follow_up_uses_standalone_question(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(
        follow_up,
        "invoke_with_structured_output",
        lambda *args, **kwargs: SimpleNamespace(
            is_follow_up=True,
            standalone_question="Show revenue for August",
        ),
    )

    is_follow_up, processing_question = follow_up.resolve_follow_up(
        question="What about August?", history=_HISTORY, llm=object()
    )
    assert is_follow_up
    assert "Show revenue for August" in processing_question
    assert "Show revenue for July" in processing_question
    assert "What about August?" in processing_question


def test_resolver_failure_falls_back_to_original(monkeypatch: MonkeyPatch) -> None:
    def raise_error(*args, **kwargs):
        raise RuntimeError("LLM unavailable")

    monkeypatch.setattr(follow_up, "invoke_with_structured_output", raise_error)

    assert follow_up.resolve_follow_up(
        question="What about August?", history=_HISTORY, llm=object()
    ) == (False, "What about August?")


def test_chinese_follow_up_keeps_constraints_and_literals(
    monkeypatch: MonkeyPatch,
) -> None:
    def reply(llm, messages, schema):
        prompt = messages[0].content
        assert "已结束的对话：" in prompt
        assert "SELECT status FROM accounts" in prompt
        assert "ACTIVE" in prompt
        assert "COMPLETED CONVERSATION HISTORY" not in prompt
        return SimpleNamespace(
            is_follow_up=True, standalone_question="统计八月 ACTIVE 账户的数量"
        )

    monkeypatch.setattr(follow_up, "invoke_with_structured_output", reply)
    is_follow_up, question = follow_up.resolve_follow_up(
        question="那八月呢？",
        history=[
            {
                "question": "统计七月 ACTIVE 账户数量",
                "sql_code": "SELECT status FROM accounts",
            }
        ],
        llm=object(),
        locale="zh-CN",
    )
    assert is_follow_up
    assert "统计八月 ACTIVE 账户的数量" in question
    assert "最新追问：那八月呢？" in question


def test_lossy_rewrite_keeps_prior_question_and_current_clarification(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        follow_up,
        "invoke_with_structured_output",
        lambda *args, **kwargs: SimpleNamespace(
            is_follow_up=True,
            standalone_question="List the age of each member",
        ),
    )
    history = [
        {
            "question": "How many members in Qinghe village are over 65?",
            "response": "A previous answer that may be wrong",
            "sql_code": "SELECT incorrect_sql",
        }
    ]
    is_follow_up, processing_question = follow_up.resolve_follow_up(
        question="Deduplicate by identity and use the age field",
        history=history,
        llm=object(),
    )
    assert is_follow_up
    assert "How many members in Qinghe village are over 65?" in processing_question
    assert "Deduplicate by identity and use the age field" in processing_question
    assert "A previous answer that may be wrong" not in processing_question
    assert "SELECT incorrect_sql" not in processing_question


def test_follow_up_includes_only_recent_questions(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(
        follow_up,
        "invoke_with_structured_output",
        lambda *args, **kwargs: SimpleNamespace(
            is_follow_up=True,
            standalone_question="Updated question",
        ),
    )
    history = [{"question": f"Question {i}"} for i in range(5)]
    is_follow_up, processing_question = follow_up.resolve_follow_up(
        question="Change to over 70", history=history, llm=object()
    )
    assert is_follow_up
    assert "Question 0" not in processing_question
    assert "Question 1" not in processing_question
    assert all(f"Question {i}" in processing_question for i in range(2, 5))
    assert "Change to over 70" in processing_question


def test_boundary_exclusion_discards_a_reversed_draft(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(
        follow_up,
        "invoke_with_structured_output",
        lambda *args, **kwargs: SimpleNamespace(
            is_follow_up=True,
            standalone_question="青禾村65岁以下有多少党员？",
        ),
    )
    is_follow_up, processing_question = follow_up.resolve_follow_up(
        question="不包含65岁呢？",
        history=[{"question": "青禾村65岁以上有多少党员？"}],
        llm=object(),
    )
    assert is_follow_up
    assert "青禾村65岁以下有多少党员？" not in processing_question
    assert "青禾村65岁以上有多少党员？" in processing_question
    assert "不包含65岁呢？" in processing_question


def test_explicit_direction_change_keeps_rewritten_question(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        follow_up,
        "invoke_with_structured_output",
        lambda *args, **kwargs: SimpleNamespace(
            is_follow_up=True,
            standalone_question="青禾村65岁以下有多少党员？",
        ),
    )
    is_follow_up, processing_question = follow_up.resolve_follow_up(
        question="改为65岁以下，不包含65岁",
        history=[{"question": "青禾村65岁以上有多少党员？"}],
        llm=object(),
    )
    assert is_follow_up
    assert "青禾村65岁以下有多少党员？" in processing_question
    assert "改为65岁以下，不包含65岁" in processing_question


def test_boundary_direction_handles_chinese_negative_comparisons() -> None:
    assert follow_up._comparison_direction("不低于65") == 1
    assert follow_up._comparison_direction("不少于65") == 1
    assert follow_up._comparison_direction("不超过65") == -1
    assert follow_up._comparison_direction("不高于65") == -1
