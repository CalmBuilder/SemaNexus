# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from pydantic import ValidationError

from semanexus.semantic import (
    bridge_tables,
    sql_attribute_extractor,
    sql_attribute_suggester,
)
from semanexus.semantic.language import compilation_language
from semanexus.semantic.models import SqlAttributeExtractionResult, SqlAttributeProposal
from semanexus.semantic.sql_attribute_language import (
    _Correction,
    _Corrections,
    retry_sql_attribute_labels,
)


def _metric(name="TOTAL AMOUNT", description="订单金额的计算结果。"):
    return SqlAttributeProposal(
        name=name,
        description=description,
        question="Which order?",
        expression="SELECT quantity * price FROM sales.orders WHERE status = 'PAID'",
    )


def test_retry_changes_only_invalid_text_and_preserves_sql_and_other_fields():
    original = _metric()
    calls = []

    def invoke(_client, messages, schema):
        calls.append(messages)
        assert schema is _Corrections
        assert '"need_name": true' in messages[-1].content
        assert '"need_description": false' in messages[-1].content
        return _Corrections(
            corrections=[
                _Correction(key="0", name="订单总金额", description="不得覆盖原描述。"),
            ]
        )

    with compilation_language("zh-CN"):
        result = retry_sql_attribute_labels(
            [original], client=None, invoke=invoke, context="table sales.orders"
        )
    assert len(calls) == 1
    assert result[0].name == "订单总金额"
    assert result[0].description == original.description
    assert result[0].expression == original.expression
    assert result[0].question == original.question
    assert original.name == "TOTAL AMOUNT"
    with pytest.raises(ValidationError):
        _Correction(key="0", name="订单金额", expression="changed SQL")


def test_ambiguous_retry_is_skipped_and_logs_original_context(caplog):
    original = _metric()
    correction = _Corrections(
        corrections=[
            _Correction(key="0", name="订单金额"),
            _Correction(key="0", name="销售金额"),
        ]
    )
    with compilation_language("zh-CN"):
        result = retry_sql_attribute_labels(
            [original],
            client=None,
            invoke=lambda *_: correction,
            context="table sales.orders, term '订单'",
        )
    assert result == []
    assert "sales.orders" in caplog.text
    assert "TOTAL AMOUNT" in caplog.text
    assert "sql_sha256=" in caplog.text
    assert "PAID" not in caplog.text


@pytest.mark.parametrize("branch", ["table", "bridge", "history"])
def test_each_sql_generation_branch_retries_without_changing_sql(monkeypatch, branch):
    expression = "SELECT quantity * price FROM sales.orders WHERE status = 'PAID'"
    calls = []
    correction = _Corrections(
        corrections=[
            _Correction(key="0", name="订单金额", description="订单金额的计算结果。")
        ]
    )

    def invoke(_client, _messages, schema):
        calls.append(schema)
        if schema is _Corrections:
            return correction
        if branch == "table":
            return SqlAttributeExtractionResult(
                metrics=[_metric(description="Total for order")]
            )
        if branch == "bridge":
            return bridge_tables._BridgeSqlAttributeProposal(
                name="TOTAL AMOUNT",
                description="Total for order",
                expression=expression,
            )
        return sql_attribute_suggester._Suggestions(
            suggestions=[
                sql_attribute_suggester._SuggestedAttr(
                    name="TOTAL AMOUNT",
                    description="Total for order",
                    expression=expression,
                )
            ]
        )

    module = {
        "table": sql_attribute_extractor,
        "bridge": bridge_tables,
        "history": sql_attribute_suggester,
    }[branch]
    monkeypatch.setattr(module, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(module, "invoke_with_structured_output", invoke)
    with compilation_language("zh-CN"):
        if branch == "table":
            proposals = module.extract_sql_attributes(
                {"name": "orders"},
                [
                    {"name": "quantity"},
                    {"name": "price"},
                    {"name": "status", "sample_values": ["PAID"]},
                ],
                "sales",
                {"name": "订单"},
            )
        elif branch == "bridge":
            proposals = [
                module._generate_bridge_sql_attribute({"table_name": "orders"})
            ]
        else:
            proposals = module._judge_with_llm("订单", "订单记录", [(expression, 1)])
    assert len(calls) == 2
    assert proposals[0].name == "订单金额"
    assert proposals[0].expression == expression
