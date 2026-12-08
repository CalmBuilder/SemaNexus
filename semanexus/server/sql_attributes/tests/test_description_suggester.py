# SPDX-License-Identifier: Apache-2.0

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from semanexus.server.sql_attributes import description_suggester as service


@pytest.mark.parametrize(
    ("language", "cached", "fresh", "regenerate"),
    [
        ("zh-CN", "统计已导入文件的总字节数。", "unused", False),
        ("en", "Total bytes of imported files.", "unused", False),
        ("zh-CN", "Total bytes of imported files.", "统计已导入文件的总字节数。", True),
        ("en", "统计已导入文件的总字节数。", "Total bytes of imported files.", True),
    ],
)
def test_suggestion_uses_admin_language_and_reuses_matching_cache(
    monkeypatch: pytest.MonkeyPatch,
    language: str,
    cached: str,
    fresh: str,
    regenerate: bool,
) -> None:
    sql = "SELECT SUM(file_size) FROM public.import_files"
    monkeypatch.setattr(
        "semanexus.semantic.language.read_semantic_content_language", lambda: language
    )
    monkeypatch.setattr(
        service,
        "get_full_sql_attribute_by_id",
        lambda _: {
            "name": "导入字节数",
            "term_name": "导入文件",
            "expression": sql,
            "description_suggestion": cached,
        },
    )
    client = Mock()
    monkeypatch.setattr(service, "get_llm_client", client)
    invoke = Mock(return_value=SimpleNamespace(description=fresh))
    monkeypatch.setattr(service, "invoke_with_structured_output", invoke)
    save = Mock()
    monkeypatch.setattr(service, "set_sql_attribute_description_suggestion", save)

    result = service.suggest_sql_attribute_description("synthetic-attribute")

    assert result == (fresh if regenerate else cached)
    if regenerate:
        messages = invoke.call_args.args[1]
        assert sql in messages[1].content
        assert ("简体中文" in messages[0].content) == (language == "zh-CN")
        save.assert_called_once_with("synthetic-attribute", fresh)
    else:
        client.assert_not_called()
        invoke.assert_not_called()
        save.assert_not_called()


def test_wrong_language_output_is_not_saved(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "semanexus.semantic.language.read_semantic_content_language", lambda: "zh-CN"
    )
    monkeypatch.setattr(service, "get_full_sql_attribute_by_id", lambda _: {})
    monkeypatch.setattr(service, "get_llm_client", Mock())
    monkeypatch.setattr(
        service,
        "invoke_with_structured_output",
        Mock(
            return_value=SimpleNamespace(description="This is an English suggestion.")
        ),
    )
    save = Mock()
    monkeypatch.setattr(service, "set_sql_attribute_description_suggestion", save)

    assert service.suggest_sql_attribute_description("synthetic-attribute") is None
    save.assert_not_called()


def test_chinese_sentence_is_kept_but_truncated_tail_is_removed() -> None:
    assert (
        service._fit_description_suggestion("统计导入文件的总字节数。")
        == "统计导入文件的总字节数。"
    )
    text = "统计导入文件的总字节数。" + "未完成的后续说明" * 80
    assert service._fit_description_suggestion(text) == "统计导入文件的总字节数。"
