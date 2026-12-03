"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : env.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Environment bootstrap shared by all SemaNexus process entrypoints."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

_repo_root = Path(__file__).resolve().parent.parent


def load_env() -> None:
    """Load the repo-root ``.env`` file into the process environment."""
    load_dotenv(_repo_root / ".env")


def project_setting(name: str, default: str) -> str:
    """Read the named setting, or return its default when unset."""
    return os.environ.get(name, default)
