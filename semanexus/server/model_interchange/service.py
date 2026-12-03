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
import zipfile
from collections import Counter
from collections.abc import Mapping
from typing import Any

import yaml
from semanexus_ossie_converter import (
    SemaNexusConversionError,
    convert_semanexus_to_ossie,
    convert_semanexus_to_ossie_ontology,
    convert_ossie_to_semanexus,
)

from semanexus.connectors import get_connectors
from semanexus.dal import model_interchange as dal
from semanexus.dal.connections import list_connections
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
    summary = dal.apply_import_model(
        document,
        replace=replace,
        embed_buffer=embed_buffer,
    )
    summary["format"] = source_format.value
    if embed and embed_buffer is not None:
        summary["embeddings"] = flush_import_embeddings(embed_buffer)
    return summary
