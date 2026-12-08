"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : description_suggester.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

On-demand LLM description suggestion for a single SqlAttribute."""

from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, ConfigDict, Field

from semanexus.dal.sql_attributes import (
    get_full_sql_attribute_by_id,
    set_sql_attribute_description_suggestion,
)
from semanexus.semantic.language import (
    compilation_language,
    localized_prompt,
    valid_generated_text,
)
from semanexus.utils.llm_invoke import get_llm_client, invoke_with_structured_output

logger = logging.getLogger(__name__)

_DESCRIPTION_SUGGESTION_MAX_CHARS = 500

_SYSTEM_PROMPT = f"""\
You're a helpful AI assistant
with a specialization in databases and BI
with a business qualification.
In a specific business model, attributes are collected within a Business Term.
A SQL attribute is an attribute that can be defined by a SQL expression.
You will be provided with a specific attribute and the Business Term that \
contains the attribute.
Your job is to describe in up to 3 sentences and no more than \
{_DESCRIPTION_SUGGESTION_MAX_CHARS} characters the role of the given \
attribute in the business to the business expert.
Do not include the attribute name or raw SQL in your answer.
Provide clear, assertive, and confident responses.
Be certain in your responses; do not use words like 'likely' or 'maybe'.
Do not reference the industry in your answers.
Do not apologize no matter what."""

_SYSTEM_PROMPT_ZH = f"""你是数据库业务语义专家。请根据给定 SQL 属性、所属业务术语和 SQL，
用简体中文向业务人员解释该属性的含义。最多三句话，且不超过
{_DESCRIPTION_SUGGESTION_MAX_CHARS} 个字符。保留单位、技术缩写及标识符的原意。
不要重复属性名称或输出 SQL；不要添加 SQL 无法支持的业务条件、用途或事实。
句子必须完整，以中文句号、问号或叹号结尾。"""


class _DescriptionSuggestionResponse(BaseModel):
    """LLM output: a suggested description for a SqlAttribute."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(
        max_length=_DESCRIPTION_SUGGESTION_MAX_CHARS,
        description="The suggested description for the SqlAttribute.",
    )


def _fit_description_suggestion(description: str) -> str:
    """Keep LLM output within the description-size budget before caching it.

    Also guards against a response that was itself cut off mid-sentence
    (e.g. by the LLM's ``max_tokens`` limit) by trimming back to the last
    complete sentence, even when the raw text is already within budget.
    """
    suggestion = " ".join(description.split())
    if len(suggestion) > _DESCRIPTION_SUGGESTION_MAX_CHARS:
        suggestion = suggestion[:_DESCRIPTION_SUGGESTION_MAX_CHARS].rstrip()

    if suggestion and suggestion[-1] in ".!?。！？":
        return suggestion

    sentence_end = max(suggestion.rfind(mark) for mark in ".!?。！？")
    if sentence_end > 0:
        return suggestion[: sentence_end + 1]
    return ""


def suggest_sql_attribute_description(attr_id: str) -> str | None:
    """Return a cached or freshly-generated description suggestion for a SqlAttribute.

    Reads the attribute's name, parent Term, and SQL from the store via
    :func:`get_full_sql_attribute_by_id`. When a ``description_suggestion``
    is already stored in the configured content language, it is reused without
    an LLM call. A cached suggestion in the other language is regenerated.
    Otherwise the LLM drafts one, it is persisted on the node via
    :func:`set_sql_attribute_description_suggestion`, and returned.

    Returns ``None`` when the attribute doesn't exist or the LLM call
    fails/returns nothing usable — callers should treat that as "no
    suggestion available" rather than an error.
    """
    with compilation_language():
        return _suggest_in_language(attr_id)


def _suggest_in_language(attr_id: str) -> str | None:
    row = get_full_sql_attribute_by_id(attr_id)
    if row is None:
        return None

    cached = row.get("description_suggestion")
    if cached and valid_generated_text(cached, description=True):
        return cached

    prompt = localized_prompt(
        f"Attribute: {row.get('name', '')}\n"
        f"Parent term: {row.get('term_name', '')}\n"
        f"SQL: {row.get('expression', '')}",
        f"属性：{row.get('name', '')}\n"
        f"所属术语：{row.get('term_name', '')}\n"
        f"SQL：{row.get('expression', '')}",
    )

    llm = get_llm_client(temperature=0.0, max_tokens=4096)
    response = invoke_with_structured_output(
        llm,
        [
            SystemMessage(content=localized_prompt(_SYSTEM_PROMPT, _SYSTEM_PROMPT_ZH)),
            HumanMessage(content=prompt),
        ],
        _DescriptionSuggestionResponse,
    )
    if response is None:
        return None

    suggestion = _fit_description_suggestion(response.description)
    if not suggestion or not valid_generated_text(suggestion, description=True):
        return None

    set_sql_attribute_description_suggestion(attr_id, suggestion)
    return suggestion
