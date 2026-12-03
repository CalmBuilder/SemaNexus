"""
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : test_react_agent_tables.py
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0

"""

from semanexus.retrieval.text_to_sql.react.agent import tables_in_database


def test_the_submitted_database_keeps_its_tables_whatever_their_case() -> None:
    tables = [
        {"name": "orders", "database_name": "adventureworks"},
        {"name": "state_2014", "database_name": "census"},
        {"name": "legacy", "database_name": None},
        {"name": "blank", "database_name": ""},
    ]

    kept = tables_in_database(tables, "AdventureWorks")

    assert [t["name"] for t in kept] == ["orders", "legacy", "blank"]
