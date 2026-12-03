"""
 @Time    : 2026/12/02 12:04
 @Author  : zhanglp8181
 @File    : test_vault_mounts.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Verify new and explicitly configured Vault mount paths.
"""

from types import SimpleNamespace
from unittest.mock import Mock

from semanexus.connectors import vault


def test_new_vault_defaults_and_explicit_legacy_mount(monkeypatch):
    write = Mock()
    monkeypatch.setattr(
        vault,
        "get_client",
        lambda: SimpleNamespace(
            secrets=SimpleNamespace(
                kv=SimpleNamespace(v1=SimpleNamespace(create_or_update_secret=write))
            )
        ),
    )
    monkeypatch.delenv("VAULT_KV_MOUNT", raising=False)
    vault.write_secret("db", {"password": "example"})
    assert write.call_args.kwargs["mount_point"] == "semanexus"

    monkeypatch.setenv("VAULT_KV_MOUNT", "previous-mount")
    vault.write_secret("db", {"password": "example"})
    assert write.call_args.kwargs["mount_point"] == "previous-mount"


def test_auth_mount_default_and_override(monkeypatch):
    login = Mock()
    client = SimpleNamespace(auth=SimpleNamespace(approle=SimpleNamespace(login=login)))
    monkeypatch.setattr(vault.hvac, "Client", lambda **kwargs: client)
    for key in vault.REQUIRED_VAULT_ENV_VARS:
        monkeypatch.setenv(key, "test-value")
    monkeypatch.delenv("VAULT_AUTH_MOUNT", raising=False)
    vault.get_client()
    assert login.call_args.kwargs["mount_point"] == "approle"

    monkeypatch.setenv("VAULT_AUTH_MOUNT", "previous-auth")
    vault.get_client()
    assert login.call_args.kwargs["mount_point"] == "previous-auth"
