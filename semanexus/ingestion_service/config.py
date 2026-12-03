"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : config.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Read ingestion-service feature flags from the SemaNexus metadata DB.

The frontend manages these via Prisma (the ``configurations`` key/value table in
the same Postgres instance the backend uses). We read them here with psycopg so
the ingestion service can gate behaviour on them without a frontend round-trip.

The history of individual compilation passes (start/end, success) is *not*
kept here — it lives in the SemaNexus-owned ``semantic_compilation_history`` table,
see ``history.py``.
"""

from __future__ import annotations

import logging

from semanexus.infra.feature_flags import read_configuration_flag

logger = logging.getLogger(__name__)

# Key stored in the ``configurations`` table by the Semantic Compilation
# settings tab. Its value is the string ``"true"`` or ``"false"``.
SEMANTIC_COMPILATION_ENABLED_KEY = "semantic_compilation_enabled"


def is_semantic_compilation_enabled() -> bool:
    """Return whether semantic compilation is enabled in settings.

    Opt-in: a missing row (or any DB error) is treated as "disabled", so an
    instance that has never enabled it never starts compiling on its own.
    """
    return read_configuration_flag(SEMANTIC_COMPILATION_ENABLED_KEY, default=False)
