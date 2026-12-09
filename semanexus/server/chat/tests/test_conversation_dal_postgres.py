"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_conversation_dal_postgres.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Optional real-Postgres coverage for atomic message/error-marker persistence.

Set SEMANEXUS_HISTORY_TEST_DATABASE_URL to an isolated database ending in
``_test``. Each test creates and removes its own uniquely named schemas; it
never uses or alters the application's frontend schemas.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator

import psycopg
import pytest
from psycopg import sql

from semanexus.server.chat import conversation_dal as dal


@pytest.fixture
def isolated_history_db(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[tuple[str, str, str]]:
    url = os.environ.get("SEMANEXUS_HISTORY_TEST_DATABASE_URL")
    if not url:
        pytest.skip(
            "set SEMANEXUS_HISTORY_TEST_DATABASE_URL to an isolated test database"
        )

    suffix = uuid.uuid4().hex
    frontend = f"test_history_{suffix}"
    flags = f"test_history_flags_{suffix}"
    with psycopg.connect(url, connect_timeout=3) as conn:
        database = conn.execute("SELECT current_database()").fetchone()[0]
        if not database.endswith("_test"):
            pytest.fail("the explicit history test database name must end in _test")
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(frontend)))
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(flags)))
        conn.execute(
            sql.SQL("""CREATE TABLE {}.conversations (
                id uuid PRIMARY KEY, user_id text NOT NULL, title text NOT NULL,
                created_at timestamptz NOT NULL, updated_at timestamptz NOT NULL
            )""").format(sql.Identifier(frontend))
        )
        conn.execute(
            sql.SQL("""CREATE TABLE {}.messages (
                id uuid PRIMARY KEY, conversation_id uuid NOT NULL, role text NOT NULL,
                content text NOT NULL DEFAULT '', sql_code text, sql_response text, target_db text,
                created_at timestamptz NOT NULL
            )""").format(sql.Identifier(frontend))
        )
        conn.execute(
            sql.SQL("""CREATE TABLE {}.conversation_analytics (
                id uuid PRIMARY KEY, user_id text NOT NULL, source text NOT NULL,
                question text NOT NULL, question_timestamp timestamptz NOT NULL,
                response text, response_timestamp timestamptz, sql text, target_db text
            )""").format(sql.Identifier(frontend))
        )
        conn.execute(
            sql.SQL("""CREATE TABLE {}.message_flags (
                message_id uuid PRIMARY KEY REFERENCES {}.messages(id) ON DELETE CASCADE,
                is_error boolean NOT NULL
            )""").format(sql.Identifier(flags), sql.Identifier(frontend))
        )

    monkeypatch.setattr(dal, "FRONTEND_SCHEMA", frontend)
    monkeypatch.setattr(dal, "FRONTEND_I18N_SCHEMA", flags)
    monkeypatch.setattr(dal, "get_postgres_connection_string", lambda: url)
    try:
        yield url, frontend, flags
    finally:
        with psycopg.connect(url, connect_timeout=3) as conn:
            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(flags))
            )
            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(frontend))
            )


def test_error_and_normal_same_text_and_chart_marker(isolated_history_db) -> None:
    url, frontend, flags = isolated_history_db
    conversation = uuid.uuid4()
    text = "Agent failed: this text is also a normal answer"
    first = dal.prepare_conversation(
        conversation_id=conversation,
        user_id="test-user",
        question="first",
        source="app",
    )
    dal.persist_assistant_result(
        conversation_id=conversation,
        user_id="test-user",
        analytics_id=first.analytics_id,
        response=text,
        sql_code="SELECT 42",
        is_error=False,
        target_db="合成业务库",
    )
    second = dal.prepare_conversation(
        conversation_id=conversation,
        user_id="test-user",
        question="second",
        source="app",
    )
    assert len(second.history) == 1 and second.history[0].response == text
    dal.persist_assistant_result(
        conversation_id=conversation,
        user_id="test-user",
        analytics_id=second.analytics_id,
        response=text,
        sql_code=None,
        is_error=True,
    )
    dal.persist_result_message(
        conversation_id=conversation,
        user_id="test-user",
        content="chart",
        sql_response='[{"value":42}]',
    )
    with psycopg.connect(url) as conn:
        rows = conn.execute(
            sql.SQL("""SELECT m.content, f.is_error, m.sql_code, m.sql_response, m.target_db
                FROM {}.messages m JOIN {}.message_flags f ON f.message_id=m.id
                ORDER BY m.created_at, m.id""").format(
                sql.Identifier(frontend), sql.Identifier(flags)
            )
        ).fetchall()
    assert rows == [
        (text, False, "SELECT 42", None, "合成业务库"),
        (text, True, None, None, None),
        ("chart", False, None, '[{"value":42}]', None),
    ]
    with psycopg.connect(url) as conn:
        analytics = conn.execute(
            sql.SQL(
                "SELECT target_db FROM {}.conversation_analytics WHERE id=%s"
            ).format(sql.Identifier(frontend)),
            (first.analytics_id,),
        ).fetchone()
    assert analytics == ("合成业务库",)


def test_failed_flag_write_rolls_back_message_and_analytics(
    isolated_history_db,
) -> None:
    url, frontend, flags = isolated_history_db
    conversation = uuid.uuid4()
    prepared = dal.prepare_conversation(
        conversation_id=conversation,
        user_id="test-user",
        question="question",
        source="app",
    )
    with psycopg.connect(url) as conn:
        conn.execute(
            sql.SQL(
                "ALTER TABLE {}.message_flags ADD CONSTRAINT reject_error CHECK (NOT is_error)"
            ).format(sql.Identifier(flags))
        )
    with pytest.raises(psycopg.errors.CheckViolation):
        dal.persist_assistant_result(
            conversation_id=conversation,
            user_id="test-user",
            analytics_id=prepared.analytics_id,
            response="must roll back",
            sql_code="SELECT 1",
            is_error=True,
        )
    with psycopg.connect(url) as conn:
        count = conn.execute(
            sql.SQL("SELECT count(*) FROM {}.messages WHERE role='assistant'").format(
                sql.Identifier(frontend)
            )
        ).fetchone()[0]
        response = conn.execute(
            sql.SQL(
                "SELECT response FROM {}.conversation_analytics WHERE id=%s"
            ).format(sql.Identifier(frontend)),
            (prepared.analytics_id,),
        ).fetchone()[0]
        flags_count = conn.execute(
            sql.SQL("SELECT count(*) FROM {}.message_flags").format(
                sql.Identifier(flags)
            )
        ).fetchone()[0]
    assert count == flags_count == 0
    assert response is None
