"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : utils.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Zone constants, graph label helpers, and API payload formatting."""

from __future__ import annotations

from semanexus.catalog.constants import Edges, Labels

from semanexus.server.zones.constants import LABEL_ZONE

REL_CONTAINS = Edges.CONTAINS

ZONE_DATA_LABELS = (
    Labels.DB,
    Labels.SCHEMA,
    Labels.TABLE,
)

_SEMANEXUS_LABEL_TO_API_NAME: dict[str, str] = {
    Labels.DB: "db",
    Labels.SCHEMA: "schema",
    Labels.TABLE: "table",
    LABEL_ZONE: "zone",
}


def _resolve_api_name(semanexus_label: str) -> str:
    """Map a SemaNexus graph label to its API-facing name."""
    return _SEMANEXUS_LABEL_TO_API_NAME.get(semanexus_label, semanexus_label.lower())


def format_zone(
    row: dict,
    *,
    items: list[dict] | list[str] | None = None,
    enabled: bool | None = None,
    members: list[str] | None = None,
) -> dict:
    """Shape a zone row for API responses."""
    result = {
        "id": row["id"],
        "name": row["name"],
        "description": row.get("description"),
        "color": row.get("color"),
        "label": LABEL_ZONE,
        "enabled": enabled if enabled is not None else row.get("enabled", True),
        "owner_id": row.get("owner_id"),
        "members": members if members is not None else [],
    }
    if items is not None:
        result["items"] = items
    return result
