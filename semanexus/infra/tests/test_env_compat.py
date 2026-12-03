# SPDX-License-Identifier: Apache-2.0

from semanexus.env import project_setting


def test_project_setting_reads_named_variable_or_default(monkeypatch):
    monkeypatch.delenv("SEMANEXUS_PG_POOL_SIZE", raising=False)
    assert project_setting("SEMANEXUS_PG_POOL_SIZE", "5") == "5"
    monkeypatch.setenv("SEMANEXUS_PG_POOL_SIZE", "9")
    assert project_setting("SEMANEXUS_PG_POOL_SIZE", "5") == "9"
