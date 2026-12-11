"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_term_extractor.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Tests for term extraction sanitization."""

from __future__ import annotations

import re
import pytest

from semanexus.semantic.models import (
    ColumnAttributeSpec,
    ColumnDisplayNamesResult,
    RawTableTermsResult,
    RawTermProposal,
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
            assert len(columns) == 55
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
