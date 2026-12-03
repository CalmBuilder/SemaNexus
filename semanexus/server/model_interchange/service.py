"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : service.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Orchestration for native SemaNexus and Apache Ossie model YAML export/import."""

from __future__ import annotations

import io
import logging
import threading
import zipfile
from collections import Counter
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

import psycopg
import yaml
from semanexus_ossie_converter import (
    SemaNexusConversionError,
    convert_semanexus_to_ossie,
    convert_semanexus_to_ossie_ontology,
    convert_ossie_to_semanexus,
)
from sqlalchemy.exc import IntegrityError

from semanexus.connectors import get_connectors
from semanexus.dal import model_interchange as dal
from semanexus.dal import session
from semanexus.dal.connections import list_connections
from semanexus.infra.postgres import get_postgres_connection_string
from semanexus.server.model_interchange.embed import (
    ImportEmbedBuffer,
    flush_import_embeddings,
)
from semanexus.server.model_interchange.schemas import (
    ExportRequest,
    SemaNexusModelDocument,
    ModelFormat,
)

logger = logging.getLogger(__name__)

_SEMANEXUS_ROOT_KEYS = frozenset(SemaNexusModelDocument.model_fields)
# The files of an Ossie export with its ontology. The mapping references the
# other two by these names, relative to itself.
OSSIE_EXPORT_FILES = ("semantic_model.yaml", "ontology.yaml", "mapping.yaml")
_IMPORT_ADVISORY_LOCK = 0x534E494D  # SNIM: SemaNexus import model.
_IMPORT_PROCESS_LOCK = threading.Lock()


class ModelImportBusyError(RuntimeError):
    """Another model import still owns the publication boundary."""


@contextmanager
def _serialized_model_import() -> Iterator[None]:
    """Serialize catalog mutation and embedding publication across processes.

    The process lock admits at most one local request before any DAL connection
    is checked out. PostgreSQL's session advisory lock extends that boundary to
    other workers and remains held through the post-commit embedding flush.
    A dedicated psycopg connection keeps admission out of the shared DAL pool.
    """
    # Fail fast so concurrent imports do not occupy every shared worker while
    # waiting; callers receive a retryable 503 instead.
    if not _IMPORT_PROCESS_LOCK.acquire(blocking=False):
        raise ModelImportBusyError("Another model import is still in progress")
    try:
        if session.get_engine().dialect.name != "postgresql":
            yield
            return
        with psycopg.connect(
            get_postgres_connection_string(),
            autocommit=True,
            connect_timeout=3,
        ) as connection:
            acquired = connection.execute(
                "SELECT pg_try_advisory_lock(%s)", (_IMPORT_ADVISORY_LOCK,)
            ).fetchone()
            if not acquired or not acquired[0]:
                raise ModelImportBusyError("Another model import is still in progress")
            # Keep the lock across the embedding flush as well as the catalog
            # transaction so a later import cannot publish its vectors first.
            #
            # This is a session lock, not a lease. If this dedicated connection
            # drops while the body is running, PostgreSQL releases the lock and
            # the local import cannot detect that until the connection is used
            # again. The process lock still protects this worker, but another
            # worker could then start an import; that rare failure mode is accepted.
            # Closing this dedicated connection releases its session lock without
            # risking a cleanup query masking the committed import result.
            yield
    finally:
        _IMPORT_PROCESS_LOCK.release()


def _dialect_by_database_name() -> dict[str, str]:
    """Resolve SQL dialect strings keyed by catalog database name.

    Live connectors give the most precise dialect, but building them connects
    to every database, and one that cannot be reached would otherwise fail the
    whole export. The dialect is informational in an export, so when that
    happens the saved connection settings are used for every database instead.
    """
    dialects: dict[str, str] = {}
    try:
        connectors = get_connectors()
    except Exception as exc:
        logger.warning(
            "Could not connect to every configured database (%s); exporting "
            "dialects from the saved connection settings instead",
            exc,
        )
        connectors = []
    for connector in connectors:
        database_name = getattr(connector, "database_name", None)
        dialect = getattr(connector, "dialect", None)
        if database_name and dialect:
            dialects[str(database_name)] = str(dialect)

    for connection in list_connections():
        database_name = str(
            connection.get("database")
            or connection.get("database_name")
            or connection.get("name")
            or "",
        )
        if not database_name or database_name in dialects:
            continue
        dialect = connection.get("dialect") or connection.get("type") or ""
        dialects[database_name] = str(dialect)
    return dialects


def detect_model_format(payload: Mapping[str, Any]) -> ModelFormat:
    """Tell an Apache Ossie document apart from a native SemaNexus one.

    Only a root holding SemaNexus's own keys is read as native. Anything
    else goes to the Ossie converter, which rejects what it cannot read; read
    as native, it would validate as an empty document, and an import with
    ``replace`` would then wipe the catalog.
    """
    if _SEMANEXUS_ROOT_KEYS.intersection(payload):
        return ModelFormat.SEMANEXUS
    return ModelFormat.OSSIE


def _dump_yaml(document: SemaNexusModelDocument) -> str:
    return yaml.safe_dump(
        document.model_dump(mode="python"),
        sort_keys=False,
        default_flow_style=False,
    )


def _validate_ossie_metric_names(document: SemaNexusModelDocument) -> None:
    """Reject custom analyses that Ossie's global metric namespace cannot hold."""
    counts = Counter(
        analysis.name for analysis in document.semantic_layer.custom_analyses
    )
    duplicates = [
        f"{name!r} ({count})" for name, count in counts.items() if name and count > 1
    ]
    if duplicates:
        raise SemaNexusConversionError(
            "Cannot export custom analyses with duplicate names as Apache Ossie "
            f"metrics: {', '.join(duplicates)}"
        )


def _export_document(request: ExportRequest) -> SemaNexusModelDocument:
    """Assemble the native model document for the databases *request* scopes."""
    database_ids = request.databases
    dal.validate_database_ids(database_ids)
    rows = dal.fetch_export_rows(database_ids)
    return dal.assemble_export_document(
        rows,
        dialect_by_db_name=_dialect_by_database_name(),
        sql_column_resolver=dal.make_cached_sql_column_resolver(),
    )


def _ossie_source(document: SemaNexusModelDocument) -> str:
    """Return the native YAML the Ossie converter reads for *document*."""
    _validate_ossie_metric_names(document)
    return _dump_yaml(document)


def export_model(request: ExportRequest) -> str:
    """Export the scoped model document as a YAML string in *request.format*."""
    document = _export_document(request)
    if request.format is ModelFormat.OSSIE:
        return convert_semanexus_to_ossie(_ossie_source(document))
    return _dump_yaml(document)


def export_ossie_documents(request: ExportRequest) -> bytes:
    """Export the scoped model as a zip of three Apache Ossie documents.

    The semantic model is the one ``export_model`` returns in the Ossie format.
    The ontology holds the terms as concepts, and the mapping populates it from
    the semantic model, referencing both by their names in the zip.
    """
    source = _ossie_source(_export_document(request))
    semantic_model_file, ontology_file, mapping_file = OSSIE_EXPORT_FILES
    ontology, mapping = convert_semanexus_to_ossie_ontology(
        source,
        semantic_model_iri=f"./{semantic_model_file}",
        ontology_iri=f"./{ontology_file}",
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(semantic_model_file, convert_semanexus_to_ossie(source))
        archive.writestr(ontology_file, ontology)
        archive.writestr(mapping_file, mapping)
    return buffer.getvalue()


def import_model(
    yaml_text: str,
    *,
    replace: bool = True,
    embed: bool = True,
) -> dict[str, Any]:
    """Validate and apply a YAML model document in either supported format."""
    payload = yaml.safe_load(yaml_text)
    if not isinstance(payload, dict):
        raise ValueError("YAML document must deserialize to a mapping")
    source_format = detect_model_format(payload)
    if source_format is ModelFormat.OSSIE:
        payload = yaml.safe_load(convert_ossie_to_semanexus(yaml_text))
    document = SemaNexusModelDocument.model_validate(payload)
    embed_buffer = ImportEmbedBuffer() if embed else None
    with _serialized_model_import():
        try:
            summary = dal.apply_import_model(
                document,
                replace=replace,
                embed_buffer=embed_buffer,
            )
        except IntegrityError as exc:
            # Do not log the exception itself: SQLAlchemy includes the statement and
            # parameters in its text, and those can contain connection or user data.
            sqlstate = getattr(exc.orig, "sqlstate", None)
            constraint = getattr(
                getattr(exc.orig, "diag", None), "constraint_name", None
            )
            logger.warning(
                "Model import integrity error: sqlstate=%s constraint=%s",
                sqlstate or "unknown",
                constraint or "unknown",
            )
            if sqlstate != "23505":
                raise
            # A uniqueness race may still happen after preflight. Keep its database
            # details private and return the same conflict envelope as preflight.
            raise dal.ModelImportConflictError(
                [{"kind": "integrity_conflict", "existing_ids": []}]
            ) from exc
        summary["format"] = source_format.value
        if embed and embed_buffer is not None:
            summary["embeddings"] = flush_import_embeddings(embed_buffer)
    return summary
