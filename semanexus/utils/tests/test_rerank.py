"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_rerank.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Tests for :func:`semanexus.utils.rerank.rerank_hits`.

The two supported endpoint shapes use different ranking schemas -- the
OpenAI-compatible ``/rerank`` and structured ``/reranking`` -- so both are pinned here: a request in
the wrong shape is rejected by the server and every bridge-table owner falls
back to the first Term without anyone noticing.
"""

from __future__ import annotations

import json
from typing import Any, Callable

import httpx
import pytest

from semanexus.utils import rerank
from semanexus.utils.rerank import rerank_hits

Server = Callable[..., list[httpx.Request]]

_HITS = [
    {"id": "a", "text": "apples"},
    {"id": "b", "text": "bananas"},
    {"id": "c", "text": "cherries"},
]


@pytest.fixture
def server(
    monkeypatch: pytest.MonkeyPatch,
) -> Server:
    """Answer the next POST with *body*; returns the requests seen."""

    def _install(body: dict[str, Any], status: int = 200) -> list[httpx.Request]:
        seen: list[httpx.Request] = []

        def _post(url: str, **kwargs: Any) -> httpx.Response:
            request = httpx.Request(
                "POST", url, json=kwargs["json"], headers=kwargs["headers"]
            )
            seen.append(request)
            assert kwargs["timeout"] == rerank._TIMEOUT_S
            return httpx.Response(status, json=body, request=request)

        monkeypatch.setattr(rerank.httpx, "post", _post)
        return seen

    return _install


def test_the_inference_api_schema(server: Server) -> None:
    seen = server(
        {
            "results": [
                {"index": 2, "relevance_score": 0.9},
                {"index": 0, "relevance_score": 0.1},
            ]
        }
    )

    ranked = rerank_hits(
        "fruit",
        _HITS,
        rerank_invoke_url="https://inference.example/v1/rerank",
        model_name="m",
        api_key="sk-x",
    )

    [request] = seen
    assert str(request.url) == "https://inference.example/v1/rerank"
    assert request.headers["authorization"] == "Bearer sk-x"
    assert json.loads(request.content) == {
        "model": "m",
        "query": "fruit",
        "documents": ["apples", "bananas", "cherries"],
        "top_n": 3,
    }
    # b was not returned, so it ranks last rather than disappearing.
    assert [(h["id"], h["_rerank_score"]) for h in ranked] == [
        ("c", 0.9),
        ("a", 0.1),
        ("b", float("-inf")),
    ]


def test_the_openai_compatible_plural_reranks_endpoint(server: Server) -> None:
    seen = server(
        {
            "results": [
                {"index": 1, "relevance_score": 0.9},
                {"index": 0, "relevance_score": 0.1},
            ]
        }
    )
    url = "https://example.com/compatible-api/v1/reranks"

    ranked = rerank_hits("fruit", _HITS[:2], rerank_invoke_url=url, model_name="qwen")

    [request] = seen
    assert str(request.url) == url
    assert json.loads(request.content) == {
        "model": "qwen",
        "query": "fruit",
        "documents": ["apples", "bananas"],
        "top_n": 2,
    }
    assert [hit["id"] for hit in ranked] == ["b", "a"]


def test_the_structured_ranking_schema(server: Server) -> None:
    seen = server(
        {"rankings": [{"index": 1, "logit": 4.0}, {"index": 0, "logit": -2.0}]}
    )

    ranked = rerank_hits(
        "fruit",
        _HITS[:2],
        rerank_invoke_url="https://ranking.example/v1/retrieval/x/reranking",
        model_name="m",
        top_n=1,
    )

    [request] = seen
    assert "authorization" not in request.headers
    assert json.loads(request.content) == {
        "model": "m",
        "query": {"text": "fruit"},
        "passages": [{"text": "apples"}, {"text": "bananas"}],
        "truncate": "END",
    }
    assert [h["id"] for h in ranked] == ["b"]


def test_a_base_url_gets_the_ranking_path(server: Server) -> None:
    seen = server({"rankings": []})
    rerank_hits("q", _HITS, rerank_invoke_url="http://localhost:8015/", model_name="m")
    assert str(seen[0].url) == "http://localhost:8015/v1/ranking"


def test_an_endpoint_error_reaches_the_caller(server: Server) -> None:
    server({"error": "nope"}, status=500)
    with pytest.raises(httpx.HTTPStatusError):
        rerank_hits("q", _HITS, rerank_invoke_url="http://x/rerank", model_name="m")


def test_no_hits_makes_no_request(server: Server) -> None:
    seen = server({})
    assert (
        rerank_hits("q", [], rerank_invoke_url="http://x/rerank", model_name="m") == []
    )
    assert seen == []
