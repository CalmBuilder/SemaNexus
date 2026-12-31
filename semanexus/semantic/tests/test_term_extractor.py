"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_term_extractor.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Tests for term extraction sanitization."""

from __future__ import annotations

import re
import random

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from semanexus.semantic.models import (
    ColumnAttributeSpec,
    ColumnDisplayNamesResult,
    RawColumnAssignment,
    RawColumnAssignments,
    RawTableTermsResult,
    RawTermProposal,
    TableTermsResult,
    TermColumnRef,
)
from semanexus.semantic import term_extractor
from semanexus.semantic.language import compilation_language, valid_generated_text
from semanexus.semantic.term_extractor import _sanitize_result


def test_sanitize_uses_llm_display_names() -> None:
    specs = [
        ColumnAttributeSpec(
            source_column="amount",
            name="amount",
            datatype="numeric",
        ),
        ColumnAttributeSpec(
            source_column="status",
            name="status",
            datatype="text",
        ),
    ]
    raw = RawTableTermsResult(
        terms=[
            RawTermProposal(
                name="PurchaseOrder",
                description="A purchase order",
                attributes=[
                    TermColumnRef(
                        source_column="amount",
                        display_name="TotalAmount",
                    )
                ],
            )
        ]
    )

    result = _sanitize_result(raw, table={"name": "purchase_orders"}, specs=specs)

    assert len(result.terms) == 1
    assert result.terms[0].name == "Purchase Order"
    assigned = {a.source_column: a.display_name for a in result.terms[0].attributes}
    assert assigned == {"amount": "Total Amount", "status": "status"}
    assert specs[0].display_name == "Total Amount"
    assert specs[1].display_name == "status"


def test_sanitize_assigns_orphan_specs_to_primary_term() -> None:
    specs = [
        ColumnAttributeSpec(
            source_column="amount",
            name="amount",
            datatype="numeric",
        ),
        ColumnAttributeSpec(
            source_column="status",
            name="status",
            datatype="text",
        ),
    ]
    raw = RawTableTermsResult(
        terms=[
            RawTermProposal(
                name="Purchase Order",
                description="A purchase order",
                attributes=[
                    TermColumnRef(
                        source_column="amount",
                        display_name="Total Amount",
                    ),
                    TermColumnRef(
                        source_column="status",
                        display_name="Order Status",
                    ),
                ],
            )
        ]
    )

    result = _sanitize_result(raw, table={"name": "purchase_orders"}, specs=specs)

    assigned = {a.source_column: a.display_name for a in result.terms[0].attributes}
    assert assigned == {
        "amount": "Total Amount",
        "status": "Order Status",
    }
    assert specs[0].display_name == "Total Amount"
    assert specs[1].display_name == "Order Status"


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Customer Order", "Customer Order"),
        ("Numéro Client", "Numéro Client"),
        ("受注", "受注"),
        ("주문 내역", "주문 내역"),
        # Still rejected, as before: lowercase start, double space, leading digit.
        ("purchase order", "Fallback"),
        ("Order  Date", "Fallback"),
        ("2nd Order", "Fallback"),
        ("unknown", "Fallback"),
    ],
)
def test_llm_labels_are_accepted_in_any_script(label: str, expected: str) -> None:
    assert term_extractor._normalize_label(label, fallback="Fallback") == expected


# --------------------------------------------------------------------------
# Placeholder Terms say they are placeholders (#533)
# --------------------------------------------------------------------------


def _specs() -> list[ColumnAttributeSpec]:
    return [
        ColumnAttributeSpec(source_column="adufuturehorizon", name="adufuturehorizon"),
        ColumnAttributeSpec(source_column="ddlotsize", name="ddlotsize"),
    ]


def test_a_failed_model_call_yields_a_placeholder_that_says_why(monkeypatch) -> None:
    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(
        term_extractor, "invoke_with_structured_output", lambda *a, **k: None
    )

    result = term_extractor.extract_term({"name": "ibp_location_product"}, {}, _specs())

    assert [term.name for term in result.terms] == ["Ibp Location Product"]
    assert result.fallback_reason == "the model returned no structured result"


def test_supplement_notes_reach_the_term_prompt(monkeypatch) -> None:
    prompts: list[str] = []

    def invoke(_llm, messages, _schema):
        prompts.append(messages[1].content)
        return None

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)
    ctx = {
        "notes": [
            {"column_id": None, "column_name": None, "text": "One row per zone."},
            {"column_id": "c1", "column_name": "ddlotsize", "text": "In units."},
        ]
    }

    term_extractor.extract_term({"name": "ibp_location_product"}, ctx, _specs())

    assert "Definitions from the data owner" in prompts[0]
    assert "- One row per zone.\n- ddlotsize: In units." in prompts[0]


def test_a_term_prompt_without_notes_has_no_definitions_section(monkeypatch) -> None:
    prompts: list[str] = []

    def invoke(_llm, messages, _schema):
        prompts.append(messages[1].content)
        return None

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)

    term_extractor.extract_term({"name": "ibp_location_product"}, {}, _specs())

    assert "Definitions from the data owner" not in prompts[0]


def test_a_proposal_with_no_terms_yields_a_placeholder() -> None:
    """A proposed Term with a bad name is renamed after the table, not dropped,
    so only an empty proposal reaches this fallback."""
    raw = RawTableTermsResult(terms=[])

    result = _sanitize_result(raw, table={"name": "orders"}, specs=_specs())

    assert result.fallback_reason == "no proposed Term survived validation"


def test_no_candidate_columns_yields_a_placeholder() -> None:
    result = term_extractor.extract_term({"name": "orders"}, {}, [])

    assert result.fallback_reason == "no candidate columns"


def test_a_real_proposal_is_not_marked_as_a_placeholder() -> None:
    raw = RawTableTermsResult(
        terms=[
            RawTermProposal(
                name="Location Product",
                description="A product stocked at a location",
                attributes=[
                    TermColumnRef(source_column="ddlotsize", display_name="Lot Size")
                ],
            )
        ]
    )

    result = _sanitize_result(
        raw, table={"name": "ibp_location_product"}, specs=_specs()
    )

    assert result.fallback_reason is None


def test_wide_chinese_table_keeps_every_physical_column_and_retries_only_omissions(
    monkeypatch,
) -> None:
    specs = [
        ColumnAttributeSpec(source_column=f"measure_{i:02}", name=f"measure{i:02}")
        for i in range(55)
    ]
    batches: list[list[str]] = []

    def invoke(_client, messages, schema):
        assert "简体中文" in messages[0].content
        columns = re.findall(r"source_column=(measure_\d+)", messages[1].content)
        if schema is RawTableTermsResult:
            assert len(columns) == 40 and "measure_54" in messages[1].content
            return RawTableTermsResult(
                terms=[
                    RawTermProposal(
                        name="居民收入",
                        description="居民各项收入记录。",
                        synonyms=["Resident Income"],
                    )
                ],
                table_description="每行记录一个居民的收入。",
            )
        if schema is RawColumnAssignments:
            batches.append(columns)
            return RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column=column,
                        display_name=f"{column[-2:]}项收入（元）",
                        term="居民收入",
                    )
                    for column in columns
                ]
            )
        batches.append(columns)
        return ColumnDisplayNamesResult(
            attributes=[
                TermColumnRef(
                    source_column=column, display_name=f"{column[-2:]}项收入（元）"
                )
                for column in columns
                if column != "measure_04" or len(columns) == 1
            ]
        )

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)
    with compilation_language("zh-CN"):
        result = term_extractor.extract_term({"name": "resident_income"}, {}, specs)

    assert result.terms[0].name == "居民收入"
    assert result.terms[0].synonyms == ["Resident Income"]
    assert result.table_description == "每行记录一个居民的收入。"
    assert len(result.terms[0].attributes) == len(specs)
    assert [len(batch) for batch in batches] == [20, 1, 20, 15]
    assert batches[1] == ["measure_04"]
    assert [spec.display_name for spec in specs] == [
        f"{i:02}项收入（元）" for i in range(55)
    ]


@pytest.mark.parametrize(
    ("value", "valid"),
    [
        ("CUSTOMER RECORD", False),
        ("IMPORT FILE", False),
        ("客户 CUSTOMER RECORD", False),
        ("ETL", True),
        ("UUID", True),
        ("SHA-256", True),
        ("ETL 导入文件", True),
        ("文件 UUID", True),
    ],
)
def test_chinese_label_validation_distinguishes_abbreviations_from_english(
    value, valid
):
    with compilation_language("zh-CN"):
        assert valid_generated_text(value) is valid


@pytest.mark.parametrize(
    ("value", "valid"),
    [
        ("Customer Record", True),
        ("Numéro Client", True),
        ("주문 내역", True),
        ("客户档案", False),
        ("Province value 湖北", True),
    ],
)
def test_english_validation_preserves_unicode_and_detects_chinese_only(value, valid):
    with compilation_language("en"):
        assert valid_generated_text(value) is valid


def test_missing_descriptions_retry_only_bad_fields_without_changing_assignments(
    monkeypatch,
):
    specs = [
        ColumnAttributeSpec(source_column="file_id", name="fileId"),
        ColumnAttributeSpec(source_column="owner_id", name="ownerId"),
    ]
    initial = RawTableTermsResult(
        table_description="Files uploaded by users.",
        terms=[
            RawTermProposal(
                name="导入文件",
                description="A file imported by a user.",
                attributes=[
                    TermColumnRef(source_column="file_id", display_name="文件ID")
                ],
            ),
            RawTermProposal(
                name="用户",
                description="记录文件所属用户。",
                attributes=[
                    TermColumnRef(source_column="owner_id", display_name="用户ID")
                ],
            ),
        ],
    )
    correction = RawTableTermsResult(
        table_description="每行记录一个用户导入的文件。",
        terms=[
            RawTermProposal(
                name="导入文件",
                description="用户导入的文件记录。",
                attributes=[
                    TermColumnRef(source_column="owner_id", display_name="错误归属")
                ],
            ),
            RawTermProposal(name="用户", description="不应替换原来的用户描述。"),
        ],
    )
    calls = []

    def invoke(_client, messages, schema):
        assert schema is RawTableTermsResult
        calls.append(messages)
        if len(calls) == 1:
            return initial
        assert '"terms": ["导入文件"]' in messages[-1].content
        return correction

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)
    with compilation_language("zh-CN"):
        result = term_extractor.extract_term(
            {"name": "files", "schema_name": "sales", "id": "table-123"}, {}, specs
        )

    assert len(calls) == 2
    assert result.table_description == "每行记录一个用户导入的文件。"
    assert [term.description for term in result.terms] == [
        "用户导入的文件记录。",
        "记录文件所属用户。",
    ]
    assert [
        [attr.source_column for attr in term.attributes] for term in result.terms
    ] == [["file_id"], ["owner_id"]]
    assert result.fallback_reason is None


def test_unresolved_fields_record_exact_table_and_columns_without_losing_source(
    monkeypatch,
):
    specs = [ColumnAttributeSpec(source_column="file_id", name="fileId")]
    initial = RawTableTermsResult(
        table_description="Files uploaded.",
        terms=[RawTermProposal(name="导入文件", description="Files uploaded.")],
    )
    calls = []

    def invoke(_client, _messages, schema):
        calls.append(schema)
        return initial if len(calls) == 1 else None

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)
    with compilation_language("zh-CN"):
        result = term_extractor.extract_term(
            {"name": "files", "schema_name": "sales", "id": "table-123"}, {}, specs
        )

    assert calls == [RawTableTermsResult, RawTableTermsResult, ColumnDisplayNamesResult]
    assert result.terms[0].attributes[0].source_column == "file_id"
    assert result.terms[0].attributes[0].display_name == "fileId"
    assert result.fallback_reason is not None
    for item in (
        "sales.files",
        "table-123",
        "table.description",
        "term[导入文件].description",
        "column[file_id].display_name",
    ):
        assert item in result.fallback_reason


def test_disabled_table_descriptions_do_not_trigger_retry_or_fallback(monkeypatch):
    specs = [ColumnAttributeSpec(source_column="file_id", name="fileId")]
    proposal = RawTableTermsResult(
        terms=[
            RawTermProposal(
                name="导入文件",
                description="用户导入的文件记录。",
                attributes=[
                    TermColumnRef(source_column="file_id", display_name="文件ID")
                ],
            )
        ],
    )
    calls = []

    def invoke(_client, _messages, schema):
        calls.append(schema)
        return proposal

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)
    with compilation_language("zh-CN"):
        result = term_extractor.extract_term(
            {"name": "files"}, {}, specs, generate_table_description=False
        )
    assert calls == [RawTableTermsResult]
    assert result.fallback_reason is None


def test_duplicated_description_retry_is_left_pending(monkeypatch):
    specs = [ColumnAttributeSpec(source_column="file_id", name="fileId")]
    initial = RawTableTermsResult(
        terms=[
            RawTermProposal(
                name="导入文件",
                description="Imported file.",
                attributes=[
                    TermColumnRef(source_column="file_id", display_name="文件ID")
                ],
            )
        ],
    )
    correction = RawTableTermsResult(
        terms=[
            RawTermProposal(name="导入文件", description="用户导入的文件记录。"),
            RawTermProposal(name="导入文件", description="用户上传的文件记录。"),
        ]
    )
    replies = iter([initial, correction])
    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(
        term_extractor, "invoke_with_structured_output", lambda *_: next(replies)
    )
    with compilation_language("zh-CN"):
        result = term_extractor.extract_term(
            {"name": "files"}, {}, specs, generate_table_description=False
        )
    assert result.terms[0].description == ""
    assert "term[导入文件].description" in result.fallback_reason


@pytest.mark.parametrize(
    ("terms", "expected_error"),
    [
        (
            [
                RawTermProposal(name="文件"),
                RawTermProposal(name="用户", group_columns=["missing_col"]),
            ],
            "missing_col",
        ),
        (
            [
                RawTermProposal(name="文件"),
                RawTermProposal(name="文件", group_columns=["col_0"]),
            ],
            "duplicate term name",
        ),
        (
            [
                RawTermProposal(name="文件"),
                RawTermProposal(name="用户", group_columns=["col_0"]),
                RawTermProposal(name="单位", group_columns=["col_0"]),
            ],
            "col_0",
        ),
        (
            [
                RawTermProposal(
                    name="文件",
                    attributes=[
                        TermColumnRef(source_column="col_0", display_name="文件编号")
                    ],
                ),
                RawTermProposal(name="用户", group_columns=["col_0"]),
            ],
            "conflicting group and attribute owner",
        ),
        (
            [
                RawTermProposal(
                    name="文件",
                    attributes=[
                        TermColumnRef(source_column="col_0", display_name="文件编号"),
                        TermColumnRef(source_column="col_0", display_name="文件数量"),
                    ],
                )
            ],
            "conflicting labels",
        ),
    ],
)
def test_ambiguous_wide_groups_fail_after_one_retry(monkeypatch, terms, expected_error):
    specs = [
        ColumnAttributeSpec(source_column=f"col_{i}", name=f"col{i}") for i in range(21)
    ]
    calls = []

    def invoke(_client, _messages, schema):
        calls.append(schema)
        return RawTableTermsResult(terms=terms)

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)
    with (
        compilation_language("zh-CN"),
        pytest.raises(ValueError, match=expected_error) as error,
    ):
        term_extractor.extract_term({"name": "wide_table"}, {}, specs)
    assert "wide_table" in str(error.value)
    assert calls == [RawTableTermsResult, RawTableTermsResult]


def test_missing_narrow_group_assignment_does_not_fall_into_primary_term(monkeypatch):
    specs = [
        ColumnAttributeSpec(source_column="file_id", name="fileId"),
        ColumnAttributeSpec(source_column="owner_id", name="ownerId"),
        ColumnAttributeSpec(source_column="reviewer_id", name="reviewerId"),
    ]
    proposal = RawTableTermsResult(
        terms=[
            RawTermProposal(
                name="文件",
                attributes=[
                    TermColumnRef(source_column="file_id", display_name="文件ID")
                ],
            ),
            RawTermProposal(
                name="用户",
                attributes=[
                    TermColumnRef(source_column="owner_id", display_name="用户ID")
                ],
            ),
        ]
    )
    calls = []

    def invoke(_client, _messages, schema):
        calls.append(schema)
        return proposal

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)
    with compilation_language("zh-CN"), pytest.raises(ValueError, match="reviewer_id"):
        term_extractor.extract_term({"name": "files"}, {}, specs)
    assert calls == [RawTableTermsResult, RawTableTermsResult]


def test_prompt_prefix_is_accepted_only_for_an_exact_existing_column(monkeypatch):
    specs = [
        ColumnAttributeSpec(source_column="id", name="id"),
        ColumnAttributeSpec(source_column="source_column=literal", name="literal"),
    ]
    proposal = RawTableTermsResult(
        table_description="虚构订单的记录。",
        terms=[
            RawTermProposal(
                name="订单",
                description="每行记录一笔订单。",
                attributes=[
                    TermColumnRef(
                        source_column="source_column=id", display_name="编号"
                    ),
                    TermColumnRef(
                        source_column="source_column=literal", display_name="原列"
                    ),
                ],
            )
        ],
    )
    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(
        term_extractor, "invoke_with_structured_output", lambda *a, **k: proposal
    )
    with compilation_language("zh-CN"):
        result = term_extractor.extract_term({"name": "orders"}, {}, specs)
    assert [a.source_column for a in result.terms[0].attributes] == [
        "id",
        "source_column=literal",
    ]
    assert result.fallback_reason is None


def test_unknown_prefixed_column_is_still_rejected(monkeypatch):
    proposal = RawTableTermsResult(
        terms=[
            RawTermProposal(
                name="订单",
                description="订单记录。",
                attributes=[
                    TermColumnRef(
                        source_column="source_column=not_real", display_name="编号"
                    )
                ],
            )
        ]
    )
    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(
        term_extractor, "invoke_with_structured_output", lambda *a, **k: proposal
    )
    with compilation_language("zh-CN"), pytest.raises(ValueError, match="not_real"):
        term_extractor.extract_term(
            {"name": "orders"}, {}, [ColumnAttributeSpec(source_column="id", name="id")]
        )


def test_generated_display_name_accepts_exact_prefixed_column(monkeypatch):
    response = ColumnDisplayNamesResult(
        attributes=[
            TermColumnRef(source_column="source_column=id", display_name="编号")
        ]
    )
    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(
        term_extractor, "invoke_with_structured_output", lambda *a, **k: response
    )
    with compilation_language("zh-CN"):
        actual = term_extractor.generate_column_display_names(
            "orders", "订单", [ColumnAttributeSpec(source_column="id", name="id")]
        )
    assert actual == {"id": "编号"}


def test_display_names_do_not_reinterpret_a_real_prefixed_column(monkeypatch):
    response = ColumnDisplayNamesResult(
        attributes=[
            TermColumnRef(source_column="source_column=id", display_name="真实字段"),
            TermColumnRef(source_column="source_column=id", display_name="重复字段"),
        ]
    )
    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(
        term_extractor, "invoke_with_structured_output", lambda *a, **k: response
    )
    specs = [
        ColumnAttributeSpec(source_column="source_column=id", name="real"),
        ColumnAttributeSpec(source_column="id", name="id"),
    ]
    with compilation_language("zh-CN"):
        actual = term_extractor.generate_column_display_names("orders", "订单", specs)
    assert actual == {"source_column=id": "真实字段"}


# --------------------------------------------------------------------------
# Wide tables: every column gets a label, in batches
# --------------------------------------------------------------------------


def _wide_specs(n: int) -> list[ColumnAttributeSpec]:
    return [
        ColumnAttributeSpec(source_column=f"c{i}", name=f"c{i}", datatype="text")
        for i in range(1, n + 1)
    ]


class _FakeModel:
    """Answers the Term call and the follow-up calls; records every prompt."""

    def __init__(self, follow_ups: list[RawColumnAssignments | None]) -> None:
        self.follow_ups = list(follow_ups)
        self.calls: list[tuple[str, str, int]] = []

    def client(self, **kwargs: object) -> dict[str, object]:
        return kwargs

    def invoke(
        self,
        llm: dict[str, object],
        messages: list[BaseMessage],
        schema: type[BaseModel],
    ) -> RawTableTermsResult | RawColumnAssignments | None:
        self.calls.append((schema.__name__, messages[-1].content, llm["max_tokens"]))
        if schema is RawTableTermsResult:
            return RawTableTermsResult(
                table_description="One row per order.",
                terms=[
                    RawTermProposal(
                        name="Sales Order",
                        description="An order",
                        attributes=[
                            TermColumnRef(source_column="c1", display_name="Order Id"),
                            TermColumnRef(
                                source_column="c2", display_name="Order Date"
                            ),
                        ],
                    ),
                    RawTermProposal(
                        name="Sold To Party",
                        description="The party buying the order.",
                        attributes=[],
                    ),
                ][: 2 if "Further columns" in str(messages[-1].content) else 1],
            )
        return self.follow_ups.pop(0)


def _labels(result: TableTermsResult) -> dict[str, tuple[str, str]]:
    """Each labelled column's Term and display name; a column may have only one."""
    pairs = [
        (attr.source_column, (term.name, attr.display_name))
        for term in result.terms
        for attr in term.attributes
    ]
    columns = [column for column, _ in pairs]
    duplicates = sorted({column for column in columns if columns.count(column) > 1})
    assert not duplicates, f"assigned to more than one Term: {duplicates}"
    return dict(pairs)


def test_columns_past_the_first_batch_are_labelled_by_follow_up_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel(
        [
            RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column="c3", term="Sales Order", display_name="Net Value"
                    ),
                    RawColumnAssignment(
                        source_column="c4",
                        term="Sold To Party",
                        display_name="Customer",
                    ),
                ]
            ),
            RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column="c5", term="Sales Order", display_name="Currency"
                    )
                ]
            ),
        ]
    )
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)
    specs = _wide_specs(5)

    result = term_extractor.extract_term({"name": "vbak"}, {}, specs)

    assert result.fallback_reason is None
    assert _labels(result) == {
        "c1": ("Sales Order", "Order Id"),
        "c2": ("Sales Order", "Order Date"),
        "c3": ("Sales Order", "Net Value"),
        "c4": ("Sold To Party", "Customer"),
        "c5": ("Sales Order", "Currency"),
    }
    assert [spec.display_name for spec in specs] == [
        "Order Id",
        "Order Date",
        "Net Value",
        "Customer",
        "Currency",
    ]
    # The Term call saw only the first batch; each follow-up only its own batch.
    schemas = [name for name, _, _ in fake.calls]
    assert schemas == [
        "RawTableTermsResult",
        "RawColumnAssignments",
        "RawColumnAssignments",
    ]
    first, second, third = (prompt for _, prompt, _ in fake.calls)
    assert "source_column=c2" in first and "source_column=c3" not in first
    assert "source_column=c3" in second and "source_column=c4" in second
    assert "source_column=c5" not in second and "source_column=c5" in third
    assert "Sales Order" in second and "Sold To Party" in second


def test_supplement_notes_reach_the_follow_up_prompts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel([RawColumnAssignments(assignments=[])] * 4)
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)
    ctx = {"notes": [{"column_id": "c5", "column_name": "c5", "text": "In EUR."}]}

    term_extractor.extract_term({"name": "vbak"}, ctx, _wide_specs(5))

    follow_ups = [p for name, p, _ in fake.calls if name == "RawColumnAssignments"]
    assert follow_ups and all("- c5: In EUR." in p for p in follow_ups)


def test_a_failed_follow_up_keeps_column_names_and_is_not_a_placeholder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel([None])
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(4))

    assert result.fallback_reason is None
    assert _labels(result)["c3"] == ("Sales Order", "c3")
    assert _labels(result)["c4"] == ("Sales Order", "c4")
    assert result.unlabelled_columns == ["c3", "c4"]


def test_a_follow_up_ignores_unknown_columns_and_terms(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel(
        [
            RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column="c3",
                        term="No Such Term",
                        display_name="Net Value",
                    ),
                    RawColumnAssignment(
                        source_column="c1", term="Sold To Party", display_name="Moved"
                    ),
                    RawColumnAssignment(
                        source_column="zz", term="Sales Order", display_name="Ghost"
                    ),
                    RawColumnAssignment(
                        source_column="c3", term="Sold To Party", display_name="Again"
                    ),
                ]
            )
        ]
    )
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(3))

    labels = _labels(result)
    # An unknown Term name falls back to the first Term; the first answer wins.
    assert labels["c3"] == ("Sales Order", "Net Value")
    # A column outside the batch is not touched, and no column is invented.
    assert labels["c1"] == ("Sales Order", "Order Id")
    assert "zz" not in labels


def test_a_failed_follow_up_keeps_the_other_batches_assignments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel(
        [
            None,
            RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column="c6", term="Sold To Party", display_name="Region"
                    ),
                    RawColumnAssignment(
                        source_column="c5", term="Sales Order", display_name="Currency"
                    ),
                ]
            ),
        ]
    )
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(6))

    labels = _labels(result)
    assert labels["c5"] == ("Sales Order", "Currency")
    assert labels["c6"] == ("Sold To Party", "Region")
    assert labels["c3"] == ("Sales Order", "c3")
    assert result.fallback_reason is None
    assert result.unlabelled_columns == ["c3", "c4"]


def test_a_column_the_follow_up_leaves_out_twice_is_listed_as_unlabelled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel(
        [
            RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column="c3", term="Sales Order", display_name="Net Value"
                    )
                ]
            ),
            RawColumnAssignments(assignments=[]),
        ]
    )
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(4))

    assert _labels(result)["c3"] == ("Sales Order", "Net Value")
    assert _labels(result)["c4"] == ("Sales Order", "c4")
    assert result.unlabelled_columns == ["c4"]
    reask = fake.calls[-1][1]
    assert "source_column=c4" in reask and "source_column=c3" not in reask


def test_a_column_the_follow_up_leaves_out_is_asked_for_once_more(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel(
        [
            RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column="c3", term="Sales Order", display_name="Net Value"
                    )
                ]
            ),
            RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column="c4",
                        term="Sold To Party",
                        display_name="Customer",
                    )
                ]
            ),
        ]
    )
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(4))

    assert _labels(result)["c4"] == ("Sold To Party", "Customer")
    assert result.unlabelled_columns == []


def test_the_term_call_sees_the_later_columns_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Terms are chosen once, so a customer block after column 40 must be
    visible to that call, or no Customer Term can be proposed for it."""
    fake = _FakeModel([RawColumnAssignments(assignments=[])] * 4)
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    specs = _wide_specs(5)
    specs[3].column_description = "Ship-to customer's legal name"
    specs[4].column_description = "x" * 100

    term_extractor.extract_term({"name": "vbak"}, {}, specs)

    first = fake.calls[0][1]
    assert "source_column=c2" in first and "source_column=c3" not in first
    assert "  - c3 (text)\n" in first
    assert "  - c4 (text) — Ship-to customer's legal name\n" in first
    assert f"  - c5 (text) — {'x' * 59}…\n" in first


def test_a_later_column_the_term_call_labelled_is_not_sent_or_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel([None])
    original = fake.invoke

    def invoke(
        llm: dict[str, object], messages: list[BaseMessage], schema: type[BaseModel]
    ) -> RawTableTermsResult | RawColumnAssignments | None:
        result = original(llm, messages, schema)
        if schema is RawTableTermsResult:
            result.terms[0].attributes.append(
                TermColumnRef(source_column="c3", display_name="Net Value")
            )
        return result

    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(4))

    assert _labels(result)["c3"] == ("Sales Order", "Net Value")
    assert result.unlabelled_columns == ["c4"]
    assert "source_column=c3" not in fake.calls[1][1]


def test_a_term_left_empty_by_failed_follow_ups_is_dropped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel([None])
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(4))

    assert [term.name for term in result.terms] == ["Sales Order"]


def test_a_column_given_an_unusable_label_is_listed_as_unlabelled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel(
        [
            RawColumnAssignments(
                assignments=[
                    RawColumnAssignment(
                        source_column="c3", term="Sold To Party", display_name="unknown"
                    ),
                    RawColumnAssignment(
                        source_column="c4",
                        term="Sold To Party",
                        display_name="Customer",
                    ),
                ]
            ),
            None,
        ]
    )
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(4))

    labels = _labels(result)
    # The unusable label neither renames c3 nor moves it to the named Term.
    assert labels["c3"] == ("Sales Order", "c3")
    assert labels["c4"] == ("Sold To Party", "Customer")
    assert result.unlabelled_columns == ["c3"]


def test_a_cancelled_pass_makes_no_follow_up_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel([])
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 2)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)
    monkeypatch.setattr(term_extractor, "is_cancelled", lambda: True)

    result = term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(6))

    assert [name for name, _, _ in fake.calls] == ["RawTableTermsResult"]
    assert result.fallback_reason is None
    assert result.unlabelled_columns == ["c3", "c4", "c5", "c6"]


# --------------------------------------------------------------------------
# Acceptance: a join key and a measure past the first batch
# --------------------------------------------------------------------------


def _word(i: int) -> str:
    """A label word for filler column *i*: Aa, Ab, ... (labels start with letters)."""
    return chr(65 + (i - 1) // 26) + chr(97 + (i - 1) % 26)


# Every column of a 45-column sales-order table, with the Term and label a
# model would give it. The join key and the measure sit past the first 40.
_INTENDED = {
    **{f"misc_{i:02}": ("Sales Order", f"Misc {_word(i)}") for i in range(1, 43)},
    "sold_to_customer_id": ("Customer", "Sold To Customer Id"),
    "misc_43": ("Sales Order", "Misc Extra"),
    "net_amount": ("Sales Order", "Net Amount"),
}
_KEY, _MEASURE = "sold_to_customer_id", "net_amount"


class _IntendedModel:
    """Labels whatever columns a prompt lists by their intended Term and label.

    Answers follow-ups in reverse order, so nothing can depend on position.
    """

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def client(self, **kwargs: object) -> dict[str, object]:
        return kwargs

    def invoke(
        self,
        llm: dict[str, object],
        messages: list[BaseMessage],
        schema: type[BaseModel],
    ) -> RawTableTermsResult | RawColumnAssignments:
        prompt = str(messages[-1].content)
        self.prompts.append(prompt)
        columns = [
            line.split("source_column=", 1)[1].split(" ", 1)[0]
            for line in prompt.splitlines()
            if "source_column=" in line
        ]
        if schema is RawTableTermsResult:
            return RawTableTermsResult(
                terms=[
                    RawTermProposal(
                        name=term,
                        description="Order details for " + term,
                        attributes=[
                            TermColumnRef(source_column=c, display_name=_INTENDED[c][1])
                            for c in columns
                            if _INTENDED[c][0] == term
                        ],
                    )
                    for term in ("Sales Order", "Customer")
                ],
                table_description="Sales order details.",
            )
        return RawColumnAssignments(
            assignments=[
                RawColumnAssignment(
                    source_column=c, term=_INTENDED[c][0], display_name=_INTENDED[c][1]
                )
                for c in reversed(columns)
            ]
        )


def _ordered(order: str) -> list[str]:
    names = list(_INTENDED)
    if order == "reversed":
        return names[::-1]
    if order == "shuffled":
        random.Random(7).shuffle(names)
        return names
    if order == "measure_before_key":
        names.remove(_MEASURE)
        names.insert(names.index(_KEY), _MEASURE)
    return names


@pytest.mark.parametrize(
    "order", ["as_listed", "measure_before_key", "reversed", "shuffled"]
)
def test_a_late_join_key_and_measure_get_their_names_and_terms_in_any_order(
    monkeypatch: pytest.MonkeyPatch, order: str
) -> None:
    fake = _IntendedModel()
    # Pin the boundary, so a TERM_COLUMN_BATCH_SIZE set in the environment
    # can't move the key and measure back into the first call.
    monkeypatch.setattr(term_extractor, "TERM_COLUMN_BATCH_SIZE", 40)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)
    names = _ordered(order)
    specs = [
        ColumnAttributeSpec(source_column=n, name=n, datatype="text") for n in names
    ]

    result = term_extractor.extract_term({"name": "sales_order"}, {}, specs)

    labels = _labels(result)
    assert labels[_KEY] == ("Customer", "Sold To Customer Id")
    assert labels[_MEASURE] == ("Sales Order", "Net Amount")
    assert labels == _INTENDED
    assert result.unlabelled_columns == []
    spec_names = {spec.source_column: spec.display_name for spec in specs}
    assert spec_names[_KEY] == "Sold To Customer Id"
    assert spec_names[_MEASURE] == "Net Amount"
    if order in ("as_listed", "measure_before_key"):
        # Both really were past the first batch: the Term call never saw them.
        assert f"source_column={_KEY} " not in fake.prompts[0]
        assert f"source_column={_MEASURE} " not in fake.prompts[0]


def test_narrow_tables_make_one_call_with_the_configured_token_cap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _FakeModel([])
    monkeypatch.setattr(term_extractor, "TERM_MAX_TOKENS", 12000)
    monkeypatch.setattr(term_extractor, "get_llm_client", fake.client)
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", fake.invoke)

    term_extractor.extract_term({"name": "vbak"}, {}, _wide_specs(2))

    assert [(name, cap) for name, _, cap in fake.calls] == [
        ("RawTableTermsResult", 12000)
    ]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("", 40), ("80", 80), ("abc", 40), ("3", 40), ("201", 40), (" 120 ", 120)],
)
def test_batch_size_setting(
    monkeypatch: pytest.MonkeyPatch, raw: str, expected: int
) -> None:
    monkeypatch.setenv("TERM_COLUMN_BATCH_SIZE", raw)
    assert (
        term_extractor._env_int("TERM_COLUMN_BATCH_SIZE", 40, low=5, high=200)
        == expected
    )


@pytest.mark.parametrize(
    "label",
    [
        "End-of-Period Balance (Million Accounts)",
        "3D Print Volume (mL)",
        "Charge (Excluding VAT)",
        "Year-to-Date Sales",
    ],
)
def test_qualified_column_labels_survive_assignment_and_sanitation(
    monkeypatch: pytest.MonkeyPatch, label: str
) -> None:
    specs = [ColumnAttributeSpec(source_column="metric", name="metric")]
    calls = []

    def invoke(client, messages, schema):
        calls.append((schema, messages[0].content))
        return RawTableTermsResult(
            terms=[
                RawTermProposal(
                    name="Report",
                    description="One row per period.",
                    attributes=[
                        TermColumnRef(source_column="metric", display_name=label)
                    ],
                )
            ]
        )

    monkeypatch.setattr(term_extractor, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(term_extractor, "invoke_with_structured_output", invoke)
    with compilation_language("en"):
        result = term_extractor.extract_term(
            {"name": "reports", "description": "每个报告期一行。"}, {}, specs
        )
    assert not result.fallback_reason
    assert specs[0].display_name == label
    assert result.terms[0].attributes[0].source_column == "metric"
    assert len(calls) == 1
    assert "Use English" in calls[0][1]


@pytest.mark.parametrize(
    "label",
    [
        "unknown",
        "2nd Order",
        "bad Label (USD)",
        "Units ()",
        "Rate (USD",
        "Sales--Amount",
        "Order  Date",
        "raw_field",
        "Cost (USD);",
    ],
)
def test_malformed_column_labels_still_fall_back(label: str) -> None:
    with compilation_language("en"):
        assert not term_extractor._column_label(label)


def test_column_formatting_does_not_relax_term_or_language_checks() -> None:
    with compilation_language("zh-CN"):
        assert not term_extractor._column_label("3D Print Volume (mL)")
        assert term_extractor._column_label("用量（毫升）") == "用量（毫升）"
    with compilation_language("en"):
        assert not term_extractor._generated_label("3D Print Volume (mL)")
        assert not term_extractor._column_label("用量（毫升）")
