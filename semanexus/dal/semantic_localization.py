# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Any

from sqlalchemy import Select, insert, select, update

from semanexus.dal import schema as s
from semanexus.dal.session import store
from semanexus.dal.terms import update_term
from semanexus.semantic.constants import SEMANTIC_SOURCE

TABLE = "Table"
COLUMN = "Column"
TERM = "Term"
COLUMN_ATTRIBUTE = "ColumnAttribute"
SQL_ATTRIBUTE = "SqlAttribute"

_TABLES = {
    TABLE: s.catalog_table,
    COLUMN: s.catalog_column,
    TERM: s.term,
    COLUMN_ATTRIBUTE: s.column_attribute,
    SQL_ATTRIBUTE: s.sql_attribute,
}
_SCOPE = s.catalog_table.join(s.catalog_schema).join(s.catalog_database)
_BATCH = s.semantic_localization_batch


def list_tables() -> list[dict[str, Any]]:
    return store().query_read(
        select(
            s.catalog_table.c.id,
            s.catalog_table.c.name,
            s.catalog_schema.c.name.label("schema_name"),
            s.catalog_database.c.name.label("database_name"),
        )
        .select_from(_SCOPE)
        .order_by(
            s.catalog_database.c.name, s.catalog_schema.c.name, s.catalog_table.c.name
        )
    )


def _ordered_rows(query: Select, table: Any, *, lock: bool) -> list[dict[str, Any]]:
    query = query.order_by(*table.primary_key.columns)
    return store().query_read(query.with_for_update(of=table) if lock else query)


def load_scope(table_id: str, *, lock: bool = False) -> dict[str, Any] | None:
    """Read the metadata and links affected by a translation of this table."""
    tables = _ordered_rows(
        select(
            s.catalog_table,
            s.catalog_schema.c.name.label("schema_name"),
            s.catalog_database.c.name.label("database_name"),
        )
        .select_from(_SCOPE)
        .where(s.catalog_table.c.id == table_id),
        s.catalog_table,
        lock=lock,
    )
    if not tables:
        return None

    column = s.catalog_column
    columns = _ordered_rows(
        select(
            column.c.id,
            column.c.table_id,
            column.c.name,
            column.c.description,
            column.c.description_certified,
            column.c.data_type,
            column.c.imported_id,
        ).where(column.c.table_id == table_id),
        column,
        lock=lock,
    )

    represented = s.table__term
    terms = _ordered_rows(
        select(s.term)
        .join(represented)
        .where(
            represented.c.table_id == table_id,
            s.term.c.source == SEMANTIC_SOURCE,
        ),
        s.term,
        lock=lock,
    )
    term_ids = [term["id"] for term in terms]

    attr = s.column_attribute
    column_term = s.column_attribute__term
    attributes = _ordered_rows(
        select(attr, column_term.c.term_id)
        .select_from(attr.join(column_term))
        .where(
            (attr.c.table_id == table_id)
            | column_term.c.term_id.in_(term_ids)
            | attr.c.id.in_(
                select(s.column__has_attribute.c.attribute_id).where(
                    s.column__has_attribute.c.column_id.in_(
                        [row["id"] for row in columns]
                    )
                )
            )
        ),
        attr,
        lock=lock,
    )
    attribute_terms = _ordered_rows(
        select(column_term).where(
            column_term.c.attribute_id.in_([row["id"] for row in attributes])
        ),
        column_term,
        lock=lock,
    )
    # Include the owning term of an externally owned attribute linked to a
    # column here. Its database determines where its semantic vector lives.
    all_term_ids = set(term_ids) | {row["term_id"] for row in attributes}
    term_tables = _ordered_rows(
        select(
            represented.c.term_id,
            represented.c.table_id,
            s.catalog_table.c.name,
            s.catalog_schema.c.name.label("schema_name"),
            s.catalog_database.c.name.label("database_name"),
        )
        .select_from(represented.join(_SCOPE))
        .where(represented.c.term_id.in_(sorted(all_term_ids))),
        represented,
        lock=lock,
    )

    def column_dependencies(link: Any) -> list[dict[str, Any]]:
        return _ordered_rows(
            select(
                link.c.attribute_id,
                link.c.column_id,
                column.c.table_id,
                column.c.name.label("column_name"),
                s.catalog_table.c.name.label("name"),
                s.catalog_schema.c.name.label("schema_name"),
                s.catalog_database.c.name.label("database_name"),
            )
            .select_from(
                link.join(column).join(
                    _SCOPE, column.c.table_id == s.catalog_table.c.id
                )
            )
            .where(link.c.attribute_id.in_([row["id"] for row in attributes])),
            link,
            lock=lock,
        )

    column_links = column_dependencies(s.column__has_attribute)
    semantic_fk_links = column_dependencies(s.column__semantic_fk)

    sql_term = s.sql_attribute__term
    sql_attributes = _ordered_rows(
        select(s.sql_attribute, sql_term.c.term_id)
        .join(sql_term)
        .where(sql_term.c.term_id.in_(term_ids)),
        s.sql_attribute,
        lock=lock,
    )
    sql_attribute_terms = _ordered_rows(
        select(sql_term).where(
            sql_term.c.attribute_id.in_([row["id"] for row in sql_attributes])
        ),
        sql_term,
        lock=lock,
    )
    sql_link = s.sql_attribute__sql
    sql_tables = _ordered_rows(
        select(
            sql_link.c.attribute_id,
            sql_link.c.sql_query_id,
            s.sql_query__table.c.table_id,
            s.catalog_table.c.name,
            s.catalog_schema.c.name.label("schema_name"),
            s.catalog_database.c.name.label("database_name"),
        )
        .select_from(
            sql_link.outerjoin(
                s.sql_query__table,
                s.sql_query__table.c.sql_query_id == sql_link.c.sql_query_id,
            )
            .outerjoin(
                s.catalog_table, s.catalog_table.c.id == s.sql_query__table.c.table_id
            )
            .outerjoin(
                s.catalog_schema, s.catalog_schema.c.id == s.catalog_table.c.schema_id
            )
            .outerjoin(
                s.catalog_database,
                s.catalog_database.c.id == s.catalog_schema.c.database_id,
            )
        )
        .where(sql_link.c.attribute_id.in_([row["id"] for row in sql_attributes]))
        .order_by(s.sql_query__table.c.table_id),
        sql_link,
        lock=lock,
    )

    sql_query_ids = [row["sql_query_id"] for row in sql_tables]
    sql_queries = _ordered_rows(
        # Query counters and last-seen timestamps do not change the SQL
        # document. Including them would stale every preview on a busy catalog.
        select(s.sql_query.c.id, s.sql_query.c.sql_full_query).where(
            s.sql_query.c.id.in_(sql_query_ids)
        ),
        s.sql_query,
        lock=lock,
    )
    sql_query_tables = _ordered_rows(
        select(s.sql_query__table).where(
            s.sql_query__table.c.sql_query_id.in_(sql_query_ids)
        ),
        s.sql_query__table,
        lock=lock,
    )

    # Lock and fingerprint dependent columns and parents as well as their
    # links: they supply vector text and database/schema scope during apply.
    dependencies = column_links + semantic_fk_links
    dependent_columns = _ordered_rows(
        select(
            column.c.id,
            column.c.table_id,
            column.c.name,
            column.c.description,
            column.c.data_type,
            column.c.sample_values,
            column.c.is_unique,
        ).where(column.c.id.in_([row["column_id"] for row in dependencies])),
        column,
        lock=lock,
    )
    table_ids = {table_id} | {row["table_id"] for row in term_tables}
    table_ids.update(row["table_id"] for row in dependencies)
    table_ids.update(row["table_id"] for row in sql_tables if row["table_id"])
    dependent_tables = _ordered_rows(
        select(
            s.catalog_table.c.id,
            s.catalog_table.c.schema_id,
            s.catalog_table.c.name,
            s.catalog_table.c.description,
            s.catalog_table.c.table_type,
        ).where(s.catalog_table.c.id.in_(sorted(table_ids))),
        s.catalog_table,
        lock=lock,
    )
    dependent_schemas = _ordered_rows(
        select(
            s.catalog_schema.c.id,
            s.catalog_schema.c.database_id,
            s.catalog_schema.c.name,
        ).where(
            s.catalog_schema.c.id.in_([row["schema_id"] for row in dependent_tables])
        ),
        s.catalog_schema,
        lock=lock,
    )
    dependent_databases = _ordered_rows(
        select(s.catalog_database.c.id, s.catalog_database.c.name).where(
            s.catalog_database.c.id.in_(
                [row["database_id"] for row in dependent_schemas]
            )
        ),
        s.catalog_database,
        lock=lock,
    )

    return {
        "database": tables[0]["database_name"],
        "objects": {
            TABLE: tables,
            COLUMN: columns,
            TERM: terms,
            COLUMN_ATTRIBUTE: attributes,
            SQL_ATTRIBUTE: sql_attributes,
        },
        "term_tables": term_tables,
        "column_links": column_links,
        "semantic_fk_links": semantic_fk_links,
        "sql_tables": sql_tables,
        "attribute_terms": attribute_terms,
        "sql_attribute_terms": sql_attribute_terms,
        "sql_queries": sql_queries,
        "sql_query_tables": sql_query_tables,
        "dependent_columns": dependent_columns,
        "dependent_tables": dependent_tables,
        "dependent_schemas": dependent_schemas,
        "dependent_databases": dependent_databases,
    }


def write_fields(kind: str, object_id: str, fields: dict[str, Any]) -> None:
    allowed = {"description"}
    if kind not in {TABLE, COLUMN}:
        allowed.add("name")
    if kind == TERM:
        allowed.add("synonyms")
    if not fields or not fields.keys() <= allowed:
        raise ValueError("Invalid fields for semantic localization")
    values = dict(fields)
    if kind == TERM and "name" in values:
        # Keep the term id and rewrite the existing denormalized attribute names.
        update_term(object_id, name=values.pop("name"))
    entity = _TABLES[kind]
    if values:
        store().query_write(
            update(entity).where(entity.c.id == object_id).values(**values)
        )


def name_taken(kind: str, object_id: str, name: str, current: dict[str, Any]) -> bool:
    entity = _TABLES[kind]
    match = [entity.c.id != object_id, entity.c.name == name]
    if kind == TERM:
        match.append(entity.c.source == current["source"])
    elif kind == COLUMN_ATTRIBUTE:
        match += [
            entity.c[field] == current[field]
            for field in ("source_column", "table_id", "term_name", "source")
        ]
    return bool(store().query_read(select(entity.c.id).where(*match).limit(1)))


def list_batches(table_id: str) -> list[dict[str, Any]]:
    return store().query_read(
        select(_BATCH.c.id, _BATCH.c.status, _BATCH.c.created)
        .where(_BATCH.c.table_id == table_id)
        .order_by(_BATCH.c.created.desc())
        .limit(40)
    )


def get_batch(batch_id: str, *, lock: bool = False) -> dict[str, Any] | None:
    query = select(_BATCH).where(_BATCH.c.id == batch_id)
    rows = store().query_read(query.with_for_update() if lock else query)
    return rows[0] if rows else None


def save_preview(
    table_id: str, user_id: str, receipt: dict[str, Any]
) -> dict[str, Any]:
    return store().query_write(
        insert(_BATCH)
        .values(
            table_id=table_id,
            created_by=user_id,
            receipt=receipt,
        )
        .returning(_BATCH)
    )[0]


def save_receipt(batch_id: str, status: str, receipt: dict[str, Any]) -> dict[str, Any]:
    return store().query_write(
        update(_BATCH)
        .where(_BATCH.c.id == batch_id)
        .values(
            status=status,
            receipt=receipt,
        )
        .returning(_BATCH)
    )[0]
