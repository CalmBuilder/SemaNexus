# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import os
import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import delete, insert, select, update

from semanexus.dal import schema as s
from semanexus.dal.search import fetch_global_search, search_tokens, synonym_word_tokens
from semanexus.dal.session import store
from semanexus.dal.terms import count_terms, fetch_all_terms
from semanexus.semantic import embed as semantic_embed
from semanexus.server.semantic_compilation import localization
from semanexus.vdb import (
    DATA_VDB_COLLECTION,
    SEMANTIC_VDB_COLLECTION,
    get_data_vdb,
    get_semantic_vdb,
)
from semanexus.vdb.transactional import snapshot_rows


def test_chinese_gloss_does_not_exempt_an_english_name_from_review() -> None:
    assert not localization._already_chinese("CUSTOMER RECORD（客户）", "name")
    assert localization._already_chinese("ETL 导入文件", "name")


def _add(table, **values) -> str:
    return store().query_write(insert(table).values(**values).returning(table.c.id))[0][
        "id"
    ]


@pytest.fixture
def warehouse(monkeypatch) -> Iterator[dict[str, str]]:
    if not os.environ.get("POSTGRES_USER"):
        pytest.skip("POSTGRES_* not set")
    try:
        store().query_read("SELECT 1 FROM semantic_localization_batch LIMIT 1")
    except Exception as exc:
        pytest.skip(f"SemaNexus schema unavailable: {exc}")
    suffix = uuid.uuid4().hex[:8]
    database = f"locale_{suffix}"
    term_name = f"ETL Import File {suffix}"
    db_id = _add(s.catalog_database, name=database)
    schema = _add(s.catalog_schema, database_id=db_id, name="main")
    table = _add(
        s.catalog_table,
        name="etl_import_files",
        schema_id=schema,
        description="Imported files",
    )
    column = _add(
        s.catalog_column,
        name="created_at",
        table_id=table,
        data_type="TIMESTAMP",
        description="Approved description",
        description_certified=True,
    )
    term = _add(
        s.term,
        name=term_name,
        description="Files accepted by ETL",
        synonyms=[f"ETL 导入文件 {suffix}"],
    )
    _add_link = store().query_write
    _add_link(insert(s.table__term).values(table_id=table, term_id=term))
    attr = _add(
        s.column_attribute,
        name="Created At",
        term_name=term_name,
        source_column="created_at",
        table_id=table,
    )
    _add_link(insert(s.column_attribute__term).values(term_id=term, attribute_id=attr))
    _add_link(
        insert(s.column__has_attribute).values(attribute_id=attr, column_id=column)
    )
    new_term = f"ETL 导入文件（{suffix}）"

    def translate(_client, messages, schema):
        prompt = json.loads(messages[1].content)
        assert prompt["table"] == "etl_import_files"
        assert "sample_values" not in messages[1].content
        names = {
            "Term": new_term,
            "ColumnAttribute": "创建时间",
            "SqlAttribute": "指标",
        }
        return schema(
            translations=[
                {
                    "key": item["key"],
                    "text": names[item["kind"]]
                    if item["field"] == "name"
                    else "记录导入系统的文件。",
                }
                for item in prompt["fields"]
            ]
        )

    def embed(documents, *_args, **_kwargs):
        return [
            {**row, "metadata": {**row["metadata"], "embedding": [0.125] * 2048}}
            for row in documents
        ]

    monkeypatch.setattr(localization, "get_llm_client", lambda **_: object())
    monkeypatch.setattr(localization, "invoke_with_structured_output", translate)
    monkeypatch.setattr(localization, "embed_rows", embed)
    try:
        yield {
            "database": database,
            "schema": schema,
            "table": table,
            "term": term,
            "name": term_name,
            "new_name": new_term,
            "attr": attr,
            "suffix": suffix,
        }
    finally:
        get_data_vdb().delete_by_database(database)
        get_semantic_vdb().delete_by_database(database)
        store().query_write(
            delete(s.catalog_database).where(s.catalog_database.c.id == db_id)
        )
        store().query_write(delete(s.term).where(s.term.c.id == term))


def _ready(batch: dict) -> list[str]:
    return [row["key"] for row in batch["candidates"] if row["status"] == "ready"]


def _term(object_id: str) -> dict:
    return store().query_read(select(s.term).where(s.term.c.id == object_id))[0]


def test_unknown_blank_fields_require_individual_review() -> None:
    scope = {
        "database": "db",
        "term_tables": [],
        "column_links": [],
        "semantic_fk_links": [],
        "sql_tables": [],
        "objects": {
            "Table": [{"id": "t", "name": "files", "description": None}],
            "Column": [{"id": "c", "table_id": "t", "name": "id", "description": ""}],
            "Term": [],
            "ColumnAttribute": [],
            "SqlAttribute": [],
        },
    }
    candidates = localization._candidates(scope, "t")
    assert [(row["source"], row["status"]) for row in candidates] == [
        ("unknown", "review"),
        ("unknown", "review"),
    ]


def test_shared_attribute_refreshes_every_dependent_catalog_vector_and_rolls_back(
    warehouse,
) -> None:
    database, attr = warehouse["database"], warehouse["attr"]
    table = _add(s.catalog_table, name="other_files", schema_id=warehouse["schema"])
    direct = _add(s.catalog_column, name="direct", table_id=table, data_type="TEXT")
    reference = _add(
        s.catalog_column, name="reference", table_id=table, data_type="TEXT"
    )
    store().query_write(
        insert(s.column__has_attribute).values(attribute_id=attr, column_id=direct)
    )
    store().query_write(
        insert(s.column__semantic_fk).values(attribute_id=attr, column_id=reference)
    )
    store().query_write(
        update(s.column_attribute)
        .where(s.column_attribute.c.id == attr)
        .values(description="Old file description")
    )
    get_data_vdb().create_index()
    original = [
        {
            "row_id": str(uuid.uuid4()),
            "content": f"Original {column_id}",
            "embedding": json.dumps([0.25] * 2048),
            "database_name": database,
            "label": "Column",
            "metadata": {"id": column_id},
        }
        for column_id in (direct, reference)
    ]
    localization.vectors.replace_rows(
        DATA_VDB_COLLECTION, database, {direct: "Column", reference: "Column"}, original
    )
    previous = snapshot_rows(DATA_VDB_COLLECTION, database, [direct, reference])
    batch = localization.preview(warehouse["table"], "admin")
    item = next(
        row
        for row in batch["candidates"]
        if row["id"] == attr and row["field"] == "description"
    )
    assert item["status"] == "review"
    assert f"{database}.main.other_files" in item["tables"]
    assert (
        next(
            row["status"]
            for row in batch["candidates"]
            if row["id"] == attr and row["field"] == "name"
        )
        == "multiple_columns"
    )
    localization.apply(batch["id"], [item["key"]], "admin")
    changed = snapshot_rows(DATA_VDB_COLLECTION, database, [direct, reference])
    assert len(changed) == 2
    assert all("记录导入系统的文件" in row["content"] for row in changed)
    localization.rollback(batch["id"], "admin")
    assert snapshot_rows(DATA_VDB_COLLECTION, database, [direct, reference]) == previous


def test_sql_reference_and_cross_database_dependencies_are_visible_and_blocked(
    warehouse,
) -> None:
    database = f"external_{warehouse['suffix']}"
    db_id = _add(s.catalog_database, name=database)
    schema_id = _add(s.catalog_schema, database_id=db_id, name="external")
    other = _add(s.catalog_table, schema_id=schema_id, name="referenced")
    column = _add(s.catalog_column, name="fk", table_id=other, data_type="TEXT")
    store().query_write(
        insert(s.column__semantic_fk).values(
            attribute_id=warehouse["attr"], column_id=column
        )
    )
    sql = _add(s.sql_query, sql_full_query=f"SELECT '{warehouse['suffix']}'")
    sql_attr = _add(
        s.sql_attribute,
        name=f"Metric {warehouse['suffix']}",
        description="A metric",
        source="table",
    )
    store().query_write(
        insert(s.sql_attribute__term).values(
            attribute_id=sql_attr, term_id=warehouse["term"]
        )
    )
    store().query_write(
        insert(s.sql_attribute__sql).values(attribute_id=sql_attr, sql_query_id=sql)
    )
    store().query_write(
        insert(s.sql_query__table).values(sql_query_id=sql, table_id=other)
    )
    try:
        batch = localization.preview(warehouse["table"], "admin")
        for object_id in (warehouse["attr"], sql_attr, warehouse["term"]):
            row = next(row for row in batch["candidates"] if row["id"] == object_id)
            assert row["status"] == "cross_database"
            assert f"{database}.external.referenced" in row["tables"]
            if object_id == sql_attr:
                assert row["sql_tables"] == [f"{database}.external.referenced"]
    finally:
        store().query_write(
            delete(s.sql_attribute).where(s.sql_attribute.c.id == sql_attr)
        )
        store().query_write(delete(s.sql_query).where(s.sql_query.c.id == sql))
        store().query_write(
            delete(s.catalog_database).where(s.catalog_database.c.id == db_id)
        )


def test_mixed_alias_lookup_is_scoped_and_agrees_with_the_glossary(warehouse) -> None:
    query = f"ＥＴＬ导入文件 {warehouse['suffix']}"
    hits = fetch_global_search(
        search_tokens(query),
        {"Term"},
        include_description=True,
        synonym_tokens=synonym_word_tokens(query),
        semantic_schema_ids=[warehouse["schema"]],
    )
    assert [row["id"] for row in hits] == [warehouse["term"]]
    assert count_terms(search=query) == 1
    assert [row["id"] for row in fetch_all_terms(search=query, limit=1)] == [
        warehouse["term"]
    ]
    assert (
        fetch_global_search(
            search_tokens(query),
            {"Term"},
            include_description=True,
            synonym_tokens=synonym_word_tokens(query),
            semantic_schema_ids=["another-schema"],
        )
        == []
    )


def test_alias_refresh_replaces_missing_documents_once(warehouse, monkeypatch) -> None:
    database = warehouse["database"]
    embedder = semantic_embed.SemanticEmbedder(
        database, localization.get_embed_params(), get_semantic_vdb()
    )
    monkeypatch.setattr(semantic_embed, "embed_rows", localization.embed_rows)
    assert semantic_embed.refresh_term_alias_embeddings(embedder) == 1
    assert semantic_embed.refresh_term_alias_embeddings(embedder) == 0
    indexed = snapshot_rows(SEMANTIC_VDB_COLLECTION, database, [warehouse["term"]])
    assert (
        len(indexed) == 1
        and f"ETL 导入文件 {warehouse['suffix']}" in indexed[0]["content"]
    )


def test_preview_apply_and_rollback_preserve_ids_certification_and_vectors(
    warehouse,
) -> None:
    vdb = get_semantic_vdb()
    vdb.create_index()
    collection = SEMANTIC_VDB_COLLECTION
    term_id = warehouse["term"]
    database = warehouse["database"]
    original_rows = [
        {
            "row_id": str(uuid.uuid4()),
            "content": text,
            "embedding": json.dumps([0.25] * 2048),
            "database_name": database,
            "label": "Term",
            "metadata": {"id": term_id},
        }
        for text in ("Original Term vector text", "An older duplicate Term vector")
    ]
    localization.vectors.replace_rows(
        collection, database, {term_id: "Term"}, original_rows
    )
    previous = snapshot_rows(collection, database, [term_id])
    batch = localization.preview(warehouse["table"], "admin")
    original = _term(warehouse["term"])
    assert original["name"] == warehouse["name"]
    assert any(
        row["certified"] and row["status"] == "protected" for row in batch["candidates"]
    )
    selection = _ready(batch)
    applied = localization.apply(batch["id"], selection, "admin")
    assert applied["status"] == "applied"
    assert applied["vectors"] >= 2
    assert localization.apply(batch["id"], selection, "admin") == applied
    updated = _term(warehouse["term"])
    assert updated["name"] == warehouse["new_name"]
    assert warehouse["name"] in updated["synonyms"]
    assert store().query_read(
        select(s.column_attribute.c.term_name).where(
            s.column_attribute.c.id == warehouse["attr"]
        )
    ) == [{"term_name": updated["name"]}]
    rows = snapshot_rows(
        SEMANTIC_VDB_COLLECTION, warehouse["database"], [warehouse["term"]]
    )
    assert len(rows) == 1 and updated["name"] in rows[0]["content"]
    assert rows[0]["metadata"]["schema_names"] == ["main"]
    attrs = snapshot_rows(
        SEMANTIC_VDB_COLLECTION, warehouse["database"], [warehouse["attr"]]
    )
    assert len(attrs) == 1 and attrs[0]["metadata"]["schema_name"] == "main"
    assert localization.rollback(batch["id"], "admin")["status"] == "rolled_back"
    assert _term(warehouse["term"]) == original
    assert snapshot_rows(collection, database, [term_id]) == previous


def test_index_failure_reverts_all_formal_writes(warehouse, monkeypatch) -> None:
    batch = localization.preview(warehouse["table"], "admin")
    original = _term(warehouse["term"])
    before = localization.vectors.replace_rows

    def fail_after_write(*args, **kwargs):
        before(*args, **kwargs)
        raise RuntimeError("Injected vector write failure")

    monkeypatch.setattr(localization.vectors, "replace_rows", fail_after_write)
    with pytest.raises(RuntimeError, match="Injected vector write failure"):
        localization.apply(batch["id"], _ready(batch), "admin")
    assert (
        localization.public_batch(localization.dal.get_batch(batch["id"]))["status"]
        == "preview"
    )
    assert _term(warehouse["term"]) == original


def test_concurrent_catalog_edit_requires_a_new_preview(warehouse) -> None:
    batch = localization.preview(warehouse["table"], "admin")
    store().query_write(
        update(s.term)
        .where(s.term.c.id == warehouse["term"])
        .values(description="Manually corrected")
    )
    with pytest.raises(localization.LocalizationConflict, match="catalog changed"):
        localization.apply(batch["id"], _ready(batch), "admin")
    assert _term(warehouse["term"])["description"] == "Manually corrected"


def test_sql_activity_counter_does_not_stale_preview(warehouse) -> None:
    sql = _add(s.sql_query, sql_full_query=f"SELECT '{warehouse['suffix']}'")
    sql_attr = _add(
        s.sql_attribute,
        name=f"Metric {warehouse['suffix']}",
        description="A metric",
        source="table",
    )
    store().query_write(
        insert(s.sql_attribute__term).values(
            attribute_id=sql_attr, term_id=warehouse["term"]
        )
    )
    store().query_write(
        insert(s.sql_attribute__sql).values(attribute_id=sql_attr, sql_query_id=sql)
    )
    store().query_write(
        insert(s.sql_query__table).values(sql_query_id=sql, table_id=warehouse["table"])
    )
    try:
        batch = localization.preview(warehouse["table"], "admin")
        sql_item = next(row for row in batch["candidates"] if row["id"] == sql_attr)
        assert sql_item["sql_tables"] == [
            f"{warehouse['database']}.main.etl_import_files"
        ]
        selection = [
            row["key"]
            for row in batch["candidates"]
            if row["id"] == warehouse["term"] and row["field"] == "description"
        ]
        store().query_write(
            update(s.sql_query).where(s.sql_query.c.id == sql).values(total_counter=42)
        )
        assert (
            localization.apply(batch["id"], selection, "admin")["status"] == "applied"
        )
        assert localization.rollback(batch["id"], "admin")["status"] == "rolled_back"
    finally:
        store().query_write(
            delete(s.sql_attribute).where(s.sql_attribute.c.id == sql_attr)
        )
        store().query_write(delete(s.sql_query).where(s.sql_query.c.id == sql))


def test_rollback_preserves_unrelated_later_edit(warehouse) -> None:
    original = _term(warehouse["term"])["description"]
    batch = localization.preview(warehouse["table"], "admin")
    selection = [
        row["key"]
        for row in batch["candidates"]
        if row["id"] == warehouse["term"] and row["field"] == "description"
    ]
    localization.apply(batch["id"], selection, "admin")
    store().query_write(
        update(s.catalog_table)
        .where(s.catalog_table.c.id == warehouse["table"])
        .values(description="Later unrelated table edit")
    )
    localization.rollback(batch["id"], "admin")
    assert _term(warehouse["term"])["description"] == original
    assert (
        store().query_read(
            select(s.catalog_table.c.description).where(
                s.catalog_table.c.id == warehouse["table"]
            )
        )[0]["description"]
        == "Later unrelated table edit"
    )


@pytest.mark.parametrize(
    "later_edit",
    [{"description": "Later human correction"}, {"description_certified": True}],
)
def test_rollback_refuses_later_changes_to_localized_content(
    warehouse, later_edit
) -> None:
    batch = localization.preview(warehouse["table"], "admin")
    selection = [
        row["key"]
        for row in batch["candidates"]
        if row["id"] == warehouse["term"] and row["field"] == "description"
    ]
    localization.apply(batch["id"], selection, "admin")
    store().query_write(
        update(s.term).where(s.term.c.id == warehouse["term"]).values(**later_edit)
    )
    with pytest.raises(
        localization.LocalizationConflict, match="changed after this batch"
    ):
        localization.rollback(batch["id"], "admin")
    for key, value in later_edit.items():
        assert _term(warehouse["term"])[key] == value


@pytest.mark.parametrize("language", ["zh-CN", "en"])
def test_recover_placeholder_in_place(warehouse, monkeypatch, language):
    from semanexus.semantic import recovery
    from semanexus.semantic.language import compilation_language
    from semanexus.dal.terms import fallback_targets

    db, term = warehouse["database"], warehouse["term"]
    store().query_write(
        update(s.term)
        .where(s.term.c.id == term)
        .values(
            generation_status="fallback",
            generation_note="placeholder",
            name_certified=True,
        )
    )
    original = _term(term)
    assert fallback_targets(db) == [(warehouse["table"], term)]
    monkeypatch.setattr(recovery, "get_llm_client", lambda **_: object())
    zh = language == "zh-CN"
    name = "导入文件记录" if zh else "Imported document"

    def generate(client, messages, schema):
        assert ("简体中文" in messages[0].content) == zh
        assert "sample_values" not in messages[1].content
        return schema(
            name=name,
            description="记录导入的文件。" if zh else "Tracks imported documents.",
            attributes=[
                dict(
                    column="created_at",
                    name="创建时间" if zh else "Created on",
                    description="文件创建时间。"
                    if zh
                    else "When the document was created.",
                )
            ],
        )

    monkeypatch.setattr(recovery, "safe_invoke_with_structured_output", generate)
    with compilation_language(language):
        assert recovery.recover_placeholders(db) == 0
        assert original == _term(term)
        store().query_write(
            update(s.term).where(s.term.c.id == term).values(name_certified=False)
        )
        scope = localization._scope(warehouse["table"])
        changes = recovery.propose(scope, term)
        assert changes
        with monkeypatch.context() as m:
            m.setattr(localization, "embed_rows", lambda *_a, **_kw: [])
            with pytest.raises(RuntimeError):
                recovery.apply_changes(scope, changes, term)
            assert _term(term)["name"] == original["name"]
        store().query_write(
            update(s.column_attribute)
            .where(s.column_attribute.c.id == warehouse["attr"])
            .values(certified=True)
        )
        with pytest.raises(localization.LocalizationConflict):
            recovery.apply_changes(scope, changes, term)
        assert recovery.recover_placeholders(db) == 0
        store().query_write(
            update(s.column_attribute)
            .where(s.column_attribute.c.id == warehouse["attr"])
            .values(certified=False)
        )
        assert recovery.recover_placeholders(db) == 1
        assert recovery.recover_placeholders(db) == 0
    current = _term(term)
    assert current["name"] == name and current["generation_status"] == "generated"
    assert (
        current["generation_note"] is None and original["name"] in current["synonyms"]
    )
    assert snapshot_rows(SEMANTIC_VDB_COLLECTION, db, [term])
