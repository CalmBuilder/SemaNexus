"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_model_config.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Model settings are explicit and role-specific."""

from __future__ import annotations

import pytest

from semanexus.utils import model_config

_PREFIXES = ("DEFAULT_MODELS", "REASONING", "NON_REASONING", "EMBED", "RERANK")
_FIELDS = ("ENDPOINT", "API_KEY", "MODEL")


@pytest.fixture
def clean_env(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    for prefix in _PREFIXES:
        for field in _FIELDS:
            monkeypatch.delenv(f"{prefix}_{field}", raising=False)
    return monkeypatch


def test_unconfigured_fields_are_empty(clean_env: pytest.MonkeyPatch) -> None:
    assert model_config.resolve("REASONING", "API_KEY") == ""
    assert model_config.resolve("EMBED", "ENDPOINT") == ""


def test_an_explicit_setting_wins_over_the_default(
    clean_env: pytest.MonkeyPatch,
) -> None:
    clean_env.setenv("DEFAULT_MODELS_MODEL", "shared-chat-model")
    clean_env.setenv("REASONING_MODEL", "reasoning-model")

    assert model_config.resolve("REASONING", "MODEL") == "reasoning-model"


def test_shared_setting_fills_an_unset_role(
    clean_env: pytest.MonkeyPatch,
) -> None:
    clean_env.setenv("DEFAULT_MODELS_ENDPOINT", "https://models.example/v1")

    assert model_config.resolve("RERANK", "ENDPOINT") == "https://models.example/v1"


def test_page_reader_requires_explicit_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from semanexus.utils.model_config import resolve

    for field in ("ENDPOINT", "MODEL", "API_KEY"):
        monkeypatch.setenv(f"DEFAULT_MODELS_{field}", "chat-only")
        monkeypatch.delenv(f"PARSE_{field}", raising=False)
        assert resolve("PARSE", field) == ""
        monkeypatch.setenv(f"PARSE_{field}", "dedicated")
        assert resolve("PARSE", field) == "dedicated"
