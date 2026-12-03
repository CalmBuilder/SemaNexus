"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : __init__.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

MCP server exposing the SemaNexus semantic layer to agent harnesses."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version as _package_version

DISTRIBUTION = "semanexus-mcp"


def get_version() -> str:
    """Return this package's version, as advertised in the MCP handshake.

    Falls back rather than raising: running from a source tree that was never
    installed is a legitimate way to develop, and it should not be the reason
    the server refuses to start.
    """
    for name in (DISTRIBUTION,):
        try:
            return _package_version(name)
        except PackageNotFoundError:
            continue
    return "unknown"


__all__ = ["DISTRIBUTION", "get_version"]
