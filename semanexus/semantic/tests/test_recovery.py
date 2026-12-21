# SPDX-License-Identifier: Apache-2.0
import json
from unittest.mock import Mock
from semanexus.semantic import recovery as r


def test_retry_field_instead_of_entity(monkeypatch):
    monkeypatch.setattr(r, "get_llm_client", lambda **kw: object())
    item = r.Attribute(column="created", name="Created", description="Creation time")
    wrong = r.Proposal(
        name="Created", description="When it was created", attributes=[item]
    )
    right = r.Proposal(name="Order", description="One order", attributes=[item])
    model = Mock(side_effect=[wrong, right])
    monkeypatch.setattr(r, "safe_invoke_with_structured_output", model)
    assert r.generate("orders", {"created": "timestamp"}) == right
    assert json.loads(model.call_args.args[1][1].content) == {
        "table": "orders",
        "attributes": [{"column": "created", "type": "timestamp"}],
    }


def test_consecutive_throttling_stops_the_repair_pass(monkeypatch):
    monkeypatch.setattr(r, "fallback_targets", lambda db: [("a", "1"), ("b", "2")])
    monkeypatch.setattr(r.loc, "_scope", lambda table: {"database": "test"})
    generate = Mock(side_effect=RuntimeError("429"))
    monkeypatch.setattr(r, "propose", generate)
    assert r.recover_placeholders("test") == 0
    generate.assert_called_once()


def test_unproven_enum_values_do_not_pass_validation():
    item = r.Attribute(
        column="state", name="状态", description="1 表示生效，0 表示失效"
    )
    proposal = r.Proposal(name="订单", description="记录订单状态", attributes=[item])
    assert r._unsupported_numbers(proposal, "orders", {"state": "integer"})
    item.description = "该条记录的当前状态。"
    proposal.name = "5G 套餐"
    assert not r._unsupported_numbers(proposal, "5g_plans", {"state": "integer"})
