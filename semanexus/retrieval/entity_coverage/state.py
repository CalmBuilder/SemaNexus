"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : state.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Payload type for the entity-coverage pipeline.

Reuses ``AgentState`` and question helpers from text-to-sql.
"""

from __future__ import annotations

from typing import NotRequired, TypedDict

from semanexus.utils.retriever import Retriever
from semanexus.connectors.base import SQLDatabase

DEFAULT_MAX_DISTANCE = 0.75


class EntityCoveragePayload(TypedDict):
    """Payload for the entity-coverage agent flow."""

    question: str
    data_retriever: Retriever
    semantic_retriever: NotRequired[Retriever]
    path_state: NotRequired[dict]
    connectors: NotRequired[list[SQLDatabase]]
    acronyms: NotRequired[list[dict[str, str]]]
    custom_prompts: NotRequired[str]
    target_db: NotRequired[str]
    max_distance: NotRequired[float]
    return_uncovered_entities: NotRequired[bool]


__all__ = [
    "DEFAULT_MAX_DISTANCE",
    "EntityCoveragePayload",
]
