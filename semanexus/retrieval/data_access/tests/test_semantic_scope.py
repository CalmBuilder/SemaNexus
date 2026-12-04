# SPDX-License-Identifier: Apache-2.0

"""Schema-scoped vector candidates are constrained before top-k."""

from types import SimpleNamespace

from semanexus.retrieval.data_access.semantic_search import search_semantic_index


def test_scoped_ids_reach_the_vector_store_and_empty_kinds_are_not_queried() -> None:
    class Retriever:
        vdb_kwargs = {"vdb": SimpleNamespace(metadata_filter_format="dict")}

        def __init__(self):
            self.calls = []

        def query(self, text, top_k, vdb_kwargs):
            self.calls.append((text, top_k, vdb_kwargs))
            return [
                {
                    "text": "目标",
                    "metadata": {"id": "in", "label": "Term"},
                    "_distance": 0.3,
                }
            ]

    retriever = Retriever()
    result = search_semantic_index(
        retriever,
        "导入文件",
        label_filter=["Term", "Column"],
        per_label_k={"Term": 1, "Column": 1},
        database_name="shop",
        candidate_ids_by_label={"Term": ["in"], "Column": []},
    )
    assert [(row["label"], row["id"]) for row in result] == [("Term", "in")]
    assert retriever.calls == [
        (
            "导入文件",
            1,
            {
                "where": {"label": "Term", "database_name": "shop"},
                "metadata_ids": ["in"],
            },
        )
    ]


def test_an_empty_scope_never_asks_the_vector_store() -> None:
    class Retriever:
        vdb_kwargs = {"vdb": SimpleNamespace(metadata_filter_format="dict")}

        def query(self, *args, **kwargs):
            raise AssertionError("an empty scope must not invoke retrieval")

    assert (
        search_semantic_index(
            Retriever(), "导入文件", label_filter=["Term"], candidate_ids_by_label={}
        )
        == []
    )
