"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : model_config.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Shared resolution of model-endpoint env var triplets.

Every triplet (``REASONING``, ``NON_REASONING``, ``EMBED``, ``RERANK``) exposes
three fields — ``ENDPOINT`` (URL), ``API_KEY``, and ``MODEL`` — as
``<PREFIX>_<FIELD>`` env vars. Any field left unset falls back to the
    corresponding ``DEFAULT_MODELS_<FIELD>``, so one ``DEFAULT_MODELS_*`` triplet
    can supply the shared endpoint/key/model for all of them. There are no hidden
    provider defaults: deployments must state the endpoint and model they intend
    to use.

"""

from __future__ import annotations

import os


def _default(field: str) -> str:
    """Read the shared default for *field*, if one was explicitly configured."""
    return os.environ.get(f"DEFAULT_MODELS_{field}", "")


def resolve(prefix: str, field: str) -> str:
    """Resolve one triplet field.

    The role-specific variable wins over the shared default. An empty result
    means the deployment has not configured that field; callers should report
    the missing setting instead of silently selecting a provider.
    """
    key = f"{prefix}_{field}"
    # Do not forward shared credentials or page images to a chat endpoint.
    if prefix == "PARSE":
        return os.environ.get(key, "")
    return os.environ.get(key, "") or _default(field)
