# SPDX-License-Identifier: Apache-2.0

"""Output language for one semantic compilation, independent of UI locale."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
import re

from semanexus.infra.feature_flags import (
    SemanticContentLanguage,
    read_semantic_content_language,
)

PROMPT_REVISION = 1
_language: ContextVar[SemanticContentLanguage | None] = ContextVar(
    "semantic_content_language", default=None
)
HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U000323af]")
_LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]*")
# Recognise common technical tokens, not arbitrary capitalised English words.
# In particular, CUSTOMER RECORD is a business name, not an abbreviation.
_TECHNICAL_WORDS = frozenset(
    "AI API ASCII BI CPU CRM CSV DNS ERP ETL FTP GB GIS GPS GPU GUID HTML "
    "HTTP HTTPS ID IP JSON KB LLM MAC MB MD5 PDF RMB SDK SHA SKU SMTP SPU "
    "SQL SSO TCP TLS UDP UID URI URL USB UTF UUID XML".split()
)


@contextmanager
def compilation_language(
    language: SemanticContentLanguage | None = None,
) -> Iterator[None]:
    token = _language.set(
        language or _language.get() or read_semantic_content_language()
    )
    try:
        yield
    finally:
        _language.reset(token)


def content_language() -> SemanticContentLanguage:
    # Reusable generation helpers previously used English when called on their own.
    return _language.get() or "en"


def localized_prompt(english: str, chinese: str) -> str:
    return chinese if content_language() == "zh-CN" else english


def rationale_language() -> str:
    """Tell relationship judges which language to use for persisted reasons."""
    return localized_prompt(
        "\nWrite the rationale in English; preserve table names, column names and IDs.",
        "\n请用简体中文填写 rationale（判断理由），表名、字段名和 ID 等技术标识保持原样。",
    )


def valid_generated_text(text: str, *, description: bool = False) -> bool:
    if not text.strip():
        return False
    han = len(HAN.findall(text))
    if content_language() == "en":
        # Preserve Unicode and source names in otherwise English prose, but do
        # not accept a Chinese-only response as English output.
        latin = len(re.findall(r"[A-Za-z]", text))
        return not han or latin >= max(3, han * 2)
    words = _LATIN_WORD.findall(text)
    other_latin = sum(
        len(re.findall(r"[A-Za-z]", word))
        for word in words
        if word not in _TECHNICAL_WORDS
    )
    if description:
        return han >= 3 and han * 3 >= other_latin
    if han:
        return han * 3 >= other_latin
    return bool(words) and not other_latin


def sql_attribute_language() -> str:
    return localized_prompt(
        "",
        "\n只用简体中文填写业务名称 name 和描述 description，例如「导入文件数量」。"
        "保留 ETL、UUID 等技术缩写。此语言规则优先于英文名称示例。"
        "SQL、标识符、常量和枚举原值必须按输入保留。",
    )


def valid_sql_attribute_language(name: str, description: str) -> bool:
    return valid_generated_text(name) and valid_generated_text(
        description, description=True
    )
