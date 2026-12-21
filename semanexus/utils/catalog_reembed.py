"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : catalog_reembed.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Refresh the data-VDB rows of catalog Tables and Columns after an edit."""

from __future__ import annotations

import logging
from typing import Any

from semanexus.dal.datasources import (
    fetch_parent_table_id_for_column,
    fetch_tables_and_columns_by_node_ids,
)
from semanexus.utils.embedding import (
    embed_rows,
    get_embed_params,
    stamp_embed_model,
)
from semanexus.utils.embedding_rows import CatalogEmbeddingRowsOp
from semanexus.vdb import get_data_vdb
from semanexus.vdb.records import write_embedded_rows

logger = logging.getLogger(__name__)


def catalog_embedding_rows(
    node_ids: list[str], *, include_samples: bool = True
) -> list[dict[str, Any]]:
    """Build the current Table/Column documents for a set of catalog ids."""
    unique_ids = set(dict.fromkeys(node_ids))

    # CatalogEmbeddingRowsOp builds a column's row only under its table, so a
    # column requested alone needs that table fetched too.
    owning_table_ids = {
        table_id
        for node_id in unique_ids
        if (table_id := fetch_parent_table_id_for_column(node_id)) is not None
    }
    tables_df, columns_df, database_name = fetch_tables_and_columns_by_node_ids(
        [*node_ids, *(owning_table_ids - unique_ids)]
    )
    if tables_df.empty and columns_df.empty:
        logger.info(
            "No Table/Column rows found for node_ids=%r; skipping VDB upsert.",
            node_ids,
        )
        return []

    if not include_samples and "sample_values" in columns_df:
        columns_df = columns_df.assign(sample_values=None)
    embed_df = CatalogEmbeddingRowsOp(database_name=database_name).process(
        (tables_df, columns_df),
    )
    if embed_df.empty:
        return []

    def _row_id(row: dict[str, Any]) -> str | None:
        meta = row.get("metadata") or {}
        node_id = meta.get("id")
        return str(node_id) if node_id is not None else None

    return [
        record
        for record in embed_df.to_dict(orient="records")
        if _row_id(record) in unique_ids
    ]


def refresh_catalog_embeddings(node_ids: list[str]) -> None:
    """Delete stale VDB rows, re-embed, and append Table/Column rows."""
    records = catalog_embedding_rows(node_ids)
    if not records:
        return

    # Embedded before anything is deleted, so a failed embed leaves the old rows.
    params = get_embed_params()
    stamp_embed_model(records, params)
    rows = embed_rows(records, params, what="tabular")

    vdb = get_data_vdb()
    for nid in dict.fromkeys(node_ids):
        vdb.delete_by_id(nid)
    write_embedded_rows(vdb, rows)
