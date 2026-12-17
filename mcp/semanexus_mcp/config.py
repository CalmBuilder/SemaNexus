"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : config.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Settings for the SemaNexus MCP server, read from the environment.

The server talks to the **public** SemaNexus API, not to the Python services behind
it: those are ClusterIP-only and reachable solely through the Next.js proxy,
which is where authentication and permission checks live. So all it needs is the
base URL of a SemaNexus deployment.

It holds no credential of its own, and there is no setting that would give it
one. Callers sign in against SemaNexus itself — the same login page and the same SSO
behind it that they would meet in a browser — and every call then runs as the
person who signed in, with exactly their permissions. Nothing to mint, paste, or
share, and no way to configure a single identity that everybody silently
inherits.

That leaves ``SEMANEXUS_API_URL`` as the only setting most deployments touch. Pointing
at a laptop's stack or at a production instance differs only in that value.

``SEMANEXUS_API_INTERNAL_URL`` is for a deployment where the public address
does not route from where this server runs, for example a container behind a
proxy on the same host. This server then calls the API at the internal address,
and still sends callers to the public one to sign in.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from semanexus_mcp.i18n import DEFAULT_LOCALE, Locale, message

# The description of the public API that tools are generated from, shipped
# inside the package so the server runs from an ordinary install rather than
# only from a source checkout. Kept identical to docs/openapi/semanexus-api.json by
# `pnpm openapi`, and enforced by CI — a stale copy would silently yield a
# stale tool surface.
DEFAULT_SPEC_PATH = Path(__file__).resolve().parent / "semanexus-api.json"

DEFAULT_API_URL = "http://localhost:3000"

# 3000 frontend, 3001 backend, 3002 ingestion — this is the next free one.
DEFAULT_PORT = 3003
DEFAULT_HOST = "0.0.0.0"

# Catalog and glossary reads are ordinary API calls.
DEFAULT_TIMEOUT_S = 30.0

# One chat turn is many sequential LLM calls. The backend caps individual SQL
# statements at 30s but puts no ceiling on a whole run, so this is a client-side
# guard against waiting forever rather than a mirror of a server-side limit.
DEFAULT_CHAT_TIMEOUT_S = 900.0


def _read_env(name: str) -> str | None:
    """Read the named setting from the environment."""
    return os.environ.get(name)


class ConfigError(RuntimeError):
    """The environment does not describe a usable server."""


@dataclass(frozen=True)
class Settings:
    """Everything the server needs to start."""

    api_url: str
    spec_path: Path
    host: str
    port: int
    timeout_s: float
    chat_timeout_s: float
    # Where callers reach this server, as opposed to where it binds. Clients are
    # told to come back here after signing in, and they check that the address
    # the server names for itself is the one they dialled — so a bind address
    # that is not how anyone addresses it needs this set explicitly.
    public_url: str = ""
    locale: Locale = DEFAULT_LOCALE
    # Where this server itself calls the API, when the public address does not
    # route from here. Empty means the public address.
    internal_api_url: str = ""

    @property
    def upstream_url(self) -> str:
        """The API base URL for this server's own calls."""
        return self.internal_api_url or self.api_url


def _positive_float(name: str, default: float, locale: Locale) -> float:
    raw = _read_env(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(
            message(
                locale,
                "{name} must be a number, got {value!r}",
                "{name} 必须是数字，当前值为 {value!r}",
                name=name,
                value=raw,
            )
        ) from exc
    if value <= 0:
        raise ConfigError(
            message(
                locale,
                "{name} must be greater than zero, got {value}",
                "{name} 必须大于零，当前值为 {value}",
                name=name,
                value=value,
            )
        )
    return value


def _port(name: str, default: int, locale: Locale) -> int:
    raw = _read_env(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(
            message(
                locale,
                "{name} must be an integer, got {value!r}",
                "{name} 必须是整数，当前值为 {value!r}",
                name=name,
                value=raw,
            )
        ) from exc
    if not 1 <= value <= 65535:
        raise ConfigError(
            message(
                locale,
                "{name} must be a valid port, got {value}",
                "{name} 必须是有效端口，当前值为 {value}",
                name=name,
                value=value,
            )
        )
    return value


def _public_url(host: str, port: int) -> str:
    """Where callers reach this server, for sign-in redirects and metadata."""
    raw = (_read_env("SEMANEXUS_MCP_PUBLIC_URL") or "").strip()
    if raw:
        return raw.rstrip("/")

    # 0.0.0.0 means "every interface", which is a fine thing to bind to and a
    # useless thing to send a browser to.
    hostname = "localhost" if host in {"", "0.0.0.0", "::"} else host
    return f"http://{hostname}:{port}"


def load_settings() -> Settings:
    """Build :class:`Settings` from the environment.

    Raises :class:`ConfigError` with an actionable message rather than failing
    later on the first request.
    """

    requested_locale = (
        _read_env("SEMANEXUS_MCP_LOCALE") or DEFAULT_LOCALE
    ).strip() or DEFAULT_LOCALE
    if requested_locale not in ("zh-CN", "en"):
        raise ConfigError(
            "SEMANEXUS_MCP_LOCALE 必须为 zh-CN 或 en / must be zh-CN or en"
        )
    locale: Locale = "en" if requested_locale == "en" else "zh-CN"

    spec_path = Path(
        (_read_env("SEMANEXUS_OPENAPI_SPEC") or "").strip() or DEFAULT_SPEC_PATH
    )
    if not spec_path.is_file():
        # The packaged copy is always present in a sound install, so this is
        # either a bad SEMANEXUS_OPENAPI_SPEC override or a broken package.
        raise ConfigError(
            message(
                locale,
                "OpenAPI spec not found at {path}. Unset SEMANEXUS_OPENAPI_SPEC to use the copy shipped with semanexus-mcp, or reinstall the package.",
                "在 {path} 未找到 OpenAPI 规范。请取消设置 SEMANEXUS_OPENAPI_SPEC 以使用 semanexus-mcp 自带的副本，或重新安装软件包。",
                path=spec_path,
            )
        )

    api_url = (_read_env("SEMANEXUS_API_URL") or DEFAULT_API_URL).strip()
    host = (_read_env("SEMANEXUS_MCP_HOST") or DEFAULT_HOST).strip()
    port = _port("SEMANEXUS_MCP_PORT", DEFAULT_PORT, locale)

    return Settings(
        # Trailing slashes make httpx base_url joins produce doubled separators.
        api_url=api_url.rstrip("/"),
        spec_path=spec_path,
        host=host,
        port=port,
        timeout_s=_positive_float("SEMANEXUS_MCP_TIMEOUT_S", DEFAULT_TIMEOUT_S, locale),
        chat_timeout_s=_positive_float(
            "SEMANEXUS_MCP_CHAT_TIMEOUT_S", DEFAULT_CHAT_TIMEOUT_S, locale
        ),
        public_url=_public_url(host, port),
        locale=locale,
        internal_api_url=(_read_env("SEMANEXUS_API_INTERNAL_URL") or "")
        .strip()
        .rstrip("/"),
    )


__all__ = [
    "ConfigError",
    "DEFAULT_SPEC_PATH",
    "Settings",
    "load_settings",
]
