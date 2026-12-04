# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import logging
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from semanexus.dal import semantic_localization as dal
from semanexus.dal.schema import GroupRole
from semanexus.server.identity import resolve_internal_user
from semanexus.server.semantic_compilation import localization
from semanexus.server.users.postgres_dal import get_user_role

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/semantic-compilation/localization")


def _admin(request: Request) -> str:
    user = resolve_internal_user(request, required=True)
    if user is None or get_user_role(user) != GroupRole.ADMIN:
        raise HTTPException(
            status_code=403, detail="Semantic compilation administrator required"
        )
    return user


Admin = Annotated[str, Depends(_admin)]
BatchStatus = Literal["preview", "applied", "rolled_back"]


class TableChoice(BaseModel):
    id: str
    name: str
    schema_name: str
    database_name: str


class BatchSummary(BaseModel):
    id: str
    status: BatchStatus
    created: datetime


class LocalizationOptions(BaseModel):
    tables: list[TableChoice]
    batches: list[BatchSummary]


class Candidate(BaseModel):
    key: str
    id: str
    kind: Literal["Table", "Column", "Term", "ColumnAttribute", "SqlAttribute"]
    field: Literal["name", "description"]
    label: str
    before: str | None
    after: str | None
    source: Literal["generated", "manual", "imported", "fallback", "unknown"]
    certified: bool
    status: Literal[
        "ready",
        "review",
        "protected",
        "fallback",
        "already_chinese",
        "cross_database",
        "multiple_columns",
        "name_conflict",
        "missing_translation",
        "missing_sql",
    ]
    tables: list[str]
    sql_tables: list[str] = Field(default_factory=list)
    affects_index: bool


class Batch(BatchSummary):
    table_id: str
    candidates: list[Candidate]
    selected: list[str]
    vectors: int


class PreviewBody(BaseModel):
    table_id: str = Field(min_length=1)


class ApplyBody(BaseModel):
    action: Literal["apply"]
    selection: list[str] = Field(min_length=1)


class RollbackBody(BaseModel):
    action: Literal["rollback"]


@router.get("", response_model=LocalizationOptions)
def options(
    user_id: Admin, table_id: str | None = Query(default=None)
) -> dict[str, Any]:
    """List the catalog tables and the recent localization batches for a selected table."""
    return {
        "tables": [] if table_id else dal.list_tables(),
        "batches": dal.list_batches(table_id) if table_id else [],
    }


@router.post("", response_model=Batch)
def preview(body: PreviewBody, user_id: Admin) -> dict[str, Any]:
    """Prepare a preview of Simplified Chinese translations from catalog metadata."""
    try:
        return localization.preview(body.table_id, user_id)
    except localization.LocalizationNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except IntegrityError as exc:
        raise HTTPException(
            status_code=409, detail="The selected table changed"
        ) from exc


@router.get("/{batch_id}", response_model=Batch)
def batch_detail(batch_id: str, user_id: Admin) -> dict[str, Any]:
    """Read a saved localization preview or receipt."""
    result = dal.get_batch(batch_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Localization batch not found")
    return localization.public_batch(result)


@router.post("/{batch_id}", response_model=Batch)
def apply_or_rollback(
    batch_id: str,
    body: Annotated[ApplyBody | RollbackBody, Field(discriminator="action")],
    user_id: Admin,
) -> dict[str, Any]:
    """Apply selected preview changes or restore the batch's prior text and vectors."""
    try:
        if isinstance(body, ApplyBody):
            return localization.apply(batch_id, body.selection, user_id)
        return localization.rollback(batch_id, user_id)
    except localization.LocalizationNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except localization.LocalizationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="A conflicting catalog or search index edit occurred",
        ) from exc
    except RuntimeError as exc:
        logger.exception("Semantic localization failed for batch %s", batch_id)
        raise HTTPException(
            status_code=502, detail="Unable to prepare or restore the search index"
        ) from exc
