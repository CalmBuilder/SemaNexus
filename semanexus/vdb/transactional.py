# SPDX-License-Identifier: Apache-2.0

"""Replace a checked set of vector rows on the active catalog transaction."""

from __future__ import annotations

import json
from typing import Any

from semanexus.dal.session import store
from semanexus.vdb import DATA_VDB_COLLECTION, SEMANTIC_VDB_COLLECTION, VDB_SCHEMA
from semanexus.vdb.postgres import _row_id
from semanexus.vdb.records import to_vdb_records


def qualified_collection(collection: str) -> str:
    if collection not in (DATA_VDB_COLLECTION, SEMANTIC_VDB_COLLECTION):
        raise ValueError("Unsupported collection for semantic localization")
    return f'"{VDB_SCHEMA}"."{collection}"'


def lock_collections(collections: list[str]) -> None:
    # Index writes from the existing vector store use other connections. Take a
    # short writer lock, including when an expected id has no row to lock yet.
    for collection in sorted(collections):
        store().query_write(
            f"LOCK TABLE {qualified_collection(collection)} IN SHARE ROW EXCLUSIVE MODE"
        )


def snapshot_rows(
    collection: str, database: str, ids: list[str], *, include_embedding: bool = True
) -> list[dict[str, Any]]:
    embedding = "embedding::text" if include_embedding else "NULL"
    return store().query_read(
        f"""SELECT langchain_id::text AS row_id, content, {embedding} AS embedding,
                   database_name, label, langchain_metadata AS metadata
            FROM {qualified_collection(collection)}
            WHERE database_name = :database AND langchain_metadata ->> 'id' = ANY(:ids)
            ORDER BY langchain_id""",
        {"database": database, "ids": ids},
    )


def prepare_rows(
    collection: str, embedded: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    groups = to_vdb_records(embedded)
    records = groups[0] if groups else []
    if len(records) != len(embedded):
        raise RuntimeError("Missing localization vector payload")
    columns = store().query_read(
        "SELECT atttypmod AS dimensions FROM pg_attribute WHERE attrelid = to_regclass(:collection) "
        "AND attname = 'embedding' AND NOT attisdropped",
        {"collection": qualified_collection(collection)},
    )
    if not columns:
        raise RuntimeError("The semantic localization vector collection is unavailable")
    dimensions = columns[0]["dimensions"]
    rows = []
    for record in records:
        metadata = {**record["metadata"], "document_type": record["document_type"]}
        values = [float(value) for value in metadata.pop("embedding")]
        if dimensions > 0 and len(values) != dimensions:
            raise RuntimeError(
                f"Embedding dimension {len(values)} does not match {dimensions} in {collection}"
            )
        embedding = json.dumps(values, allow_nan=False)
        rows.append(
            {
                "row_id": _row_id(metadata),
                "content": metadata["content"],
                "embedding": embedding,
                "database_name": metadata["database_name"],
                "label": metadata["label"],
                "metadata": metadata,
            }
        )
    return rows


def replace_rows(
    collection: str, database: str, targets: dict[str, str], rows: list[dict[str, Any]]
) -> None:
    """Delete every version of these ids and insert the full replacement set."""
    for row in rows:
        if (
            row["database_name"] != database
            or targets.get(row["metadata"]["id"]) != row["label"]
        ):
            raise RuntimeError("Localization vector target changed")
    table = qualified_collection(collection)
    deleted = store().query_write(
        f"""DELETE FROM {table}
            WHERE database_name = :database AND langchain_metadata ->> 'id' = ANY(:ids)
            RETURNING langchain_metadata ->> 'id' AS id, label""",
        {"database": database, "ids": list(targets)},
    )
    if any(targets[row["id"]] != row["label"] for row in deleted):
        raise RuntimeError("Unexpected vector label for localization target")
    for row in rows:
        store().query_write(
            f"""INSERT INTO {table}
                    (langchain_id, content, embedding, database_name, label, langchain_metadata)
                VALUES (CAST(:row_id AS uuid), :content, CAST(:embedding AS vector),
                        :database_name, :label, CAST(:metadata AS json))""",
            {
                **row,
                "metadata": json.dumps(
                    row["metadata"], ensure_ascii=False, allow_nan=False
                ),
            },
        )
