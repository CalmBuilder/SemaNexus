"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_i18n.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

The MCP locale changes presentation without changing its tool contract."""

from __future__ import annotations

import asyncio
import json
from copy import deepcopy
from functools import partial
from typing import Any

import httpx
import pytest
from fastmcp import Client, FastMCP
from fastmcp.exceptions import ToolError

from semanexus_mcp import chat, readiness, server
from semanexus_mcp.config import DEFAULT_SPEC_PATH, Settings
from semanexus_mcp.i18n import Locale, localize_generated_output_schema
from semanexus_mcp.tools import apply_description, names_by_operation_id, route_maps


def settings(locale: Locale) -> Settings:
    return Settings(
        api_url="http://example.test",
        spec_path=DEFAULT_SPEC_PATH,
        host="127.0.0.1",
        port=3003,
        timeout_s=30,
        chat_timeout_s=900,
        public_url="http://127.0.0.1:3003",
        locale=locale,
    )


def strip_metadata(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: strip_metadata(item)
            for key, item in value.items()
            if key not in {"title", "description"} or not isinstance(item, str)
        }
    if isinstance(value, list):
        return [strip_metadata(item) for item in value]
    return value


def handshake(locale: Locale) -> tuple[str, dict[str, Any]]:
    mcp, http = server.build_server(settings(locale))

    async def run() -> tuple[str, dict[str, Any]]:
        try:
            async with Client(mcp) as client:
                return client.initialize_result.instructions, {
                    tool.name: tool for tool in await client.list_tools()
                }
        finally:
            await http.aclose()

    return asyncio.run(run())


def test_handshakes_and_tools_have_both_languages_without_contract_changes() -> None:
    zh_instructions, zh_tools = handshake("zh-CN")
    en_instructions, en_tools = handshake("en")

    assert "SemaNexus" in zh_instructions
    assert "SemaNexus" in en_instructions
    assert set(zh_tools) == set(en_tools)
    for name in zh_tools:
        assert any("\u4e00" <= char <= "\u9fff" for char in zh_tools[name].description)
        assert strip_metadata(zh_tools[name].inputSchema) == strip_metadata(
            en_tools[name].inputSchema
        )
        assert strip_metadata(zh_tools[name].outputSchema) == strip_metadata(
            en_tools[name].outputSchema
        )
    assert "业务术语" in zh_tools["search_terms"].description
    assert "Search the business glossary" in en_tools["search_terms"].description
    assert (
        zh_tools["ask_question"].inputSchema["properties"]["question"]["description"]
        == "使用自然语言提出的问题。"
    )


def schema_metadata(value: Any) -> list[str]:
    """Collect schema annotations while leaving property names and values intact."""
    if isinstance(value, dict):
        result: list[str] = []
        for key, item in value.items():
            if key in {"title", "description"} and isinstance(item, str):
                result.append(item)
            elif key not in {"default", "example", "examples", "enum", "const"}:
                result.extend(schema_metadata(item))
        return result
    if isinstance(value, list):
        return [entry for item in value for entry in schema_metadata(item)]
    return []


def test_generated_output_schema_annotations_are_chinese_or_standard_acronyms() -> None:
    _, zh_tools = handshake("zh-CN")
    _, en_tools = handshake("en")
    generated = set(zh_tools) - {"ask_question", "check_readiness"}
    assert generated == {
        "describe_table",
        "get_sql_attribute",
        "get_term",
        "get_term_columns",
        "get_term_sql_attributes",
        "search_terms",
    }
    for name in generated:
        annotations = schema_metadata(zh_tools[name].outputSchema)
        assert annotations
        untranslated = [
            value
            for value in annotations
            if value not in {"ID", "SQL", "SQL ID"}
            and not any("\u4e00" <= char <= "\u9fff" for char in value)
        ]
        assert untranslated == [], (name, untranslated)
        assert strip_metadata(zh_tools[name].outputSchema) == strip_metadata(
            en_tools[name].outputSchema
        )
    assert (
        zh_tools["get_term"].outputSchema["properties"]["data"]["properties"][
            "description"
        ]["title"]
        == "描述"
    )
    assert (
        en_tools["get_term"].outputSchema["properties"]["data"]["properties"][
            "description"
        ]["title"]
        == "Description"
    )


def test_schema_localization_does_not_modify_examples_defaults_or_unknown_metadata() -> (
    None
):
    schema = {
        "title": "TermDetail",
        "description": "A description added by an external OpenAPI extension.",
        "properties": {"description": {"type": "string", "title": "Description"}},
        "default": {
            "title": "Name",
            "description": "A column with the catalog path ids needed to navigate to it.",
        },
        "examples": [{"title": "Name", "description": "Description"}],
        "enum": ["Description"],
    }
    original = deepcopy(schema)
    translated = localize_generated_output_schema(deepcopy(schema), "zh-CN")
    assert translated["title"] == "术语详情"
    assert translated["properties"]["description"]["title"] == "描述"
    for key in ("description", "default", "examples", "enum"):
        assert translated[key] == original[key]
    assert localize_generated_output_schema(deepcopy(schema), "en") == original


@pytest.mark.parametrize("locale", ["zh-CN", "en"])
def test_generated_tool_preserves_database_names_and_descriptions(
    locale: Locale,
) -> None:
    payload = {
        "data": {
            "id": "t1",
            "name": "Description",
            "description": "No description available",
        }
    }
    cfg = settings(locale)
    spec = server.load_spec(cfg)

    async def run() -> dict:
        async with httpx.AsyncClient(
            base_url=cfg.api_url,
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json=payload)
            ),
        ) as http:
            mcp = FastMCP.from_openapi(
                openapi_spec=spec,
                client=http,
                route_maps=route_maps(),
                mcp_names=names_by_operation_id(spec),
                mcp_component_fn=partial(apply_description, locale=locale),
            )
            async with Client(mcp) as client:
                response = await client.call_tool("get_term", {"term_id": "t1"})
                return response.structured_content

    assert asyncio.run(run()) == payload


@pytest.mark.parametrize(
    ("status", "connections", "databases"),
    [
        (readiness.FORBIDDEN, {"count": 1}, {"data": [{"name": "Business"}]}),
        (None, {"count": 1}, {"data": [{"name": "Business"}]}),
        ({"calculated": False}, {"count": 1}, {"data": [{"name": "Business"}]}),
        ({"calculated": True}, readiness.FORBIDDEN, {"data": [{"name": "Business"}]}),
        ({"calculated": True}, None, {"data": [{"name": "Business"}]}),
        ({"calculated": True}, {"count": 0}, {"data": [{"name": "Business"}]}),
        ({"calculated": True}, {"count": 1}, readiness.FORBIDDEN),
        ({"calculated": True}, {"count": 1}, None),
        ({"calculated": True}, {"count": 1}, {"data": []}),
    ],
)
def test_readiness_messages_are_translated_for_every_branch(
    status: Any, connections: Any, databases: Any
) -> None:
    result = readiness._summarise(status, connections, databases, "zh-CN")
    assert result.blockers or result.unverified
    assert all(
        any("\u4e00" <= char <= "\u9fff" for char in item)
        for item in result.blockers + result.unverified
    )
    if result.databases:
        assert result.databases == ["Business"]


@pytest.mark.parametrize("locale", ["zh-CN", "en"])
def test_ask_question_forwards_locale_and_preserves_returned_business_data(
    locale: Locale,
) -> None:
    captured: dict[str, Any] = {}
    answer = {
        "response": "Forbidden",
        "sql_code": "SELECT 'Forbidden'",
        "sql_response_from_db": [{"name": "Forbidden"}],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        event = {"type": "result", "answer": answer}
        return httpx.Response(
            200, content=f"data: {json.dumps(event)}\n\ndata: [DONE]\n\n"
        )

    async def run() -> Any:
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler), base_url="http://example.test"
        ) as http:
            mcp: FastMCP = FastMCP("test")
            chat.register(mcp, settings(locale), http)
            async with Client(mcp) as client:
                return (await client.call_tool("ask_question", {"question": "q"})).data

    result = asyncio.run(run())
    assert captured == {"question": "q", "locale": locale}
    assert result.answer == answer["response"]
    assert result.sql == answer["sql_code"]
    assert result.rows == answer["sql_response_from_db"]


@pytest.mark.parametrize(
    ("locale", "expected"),
    [("zh-CN", "拒绝了此问题使用的凭证"), ("en", "rejected the credentials")],
)
def test_auth_error_is_localized_and_external_detail_preserved(
    locale: Locale, expected: str
) -> None:
    async def run() -> None:
        response = httpx.Response(401, json={"detail": "database says Forbidden"})
        await chat._raise_for_status(response, locale)

    with pytest.raises(ToolError) as error:
        asyncio.run(run())
    assert expected in str(error.value)
    assert "database says Forbidden" in str(error.value)
