"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : test_identity.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Tests for the trusted Next.js-to-FastAPI identity contract."""

import pytest
from fastapi import HTTPException, Request

from semanexus.server.identity import resolve_internal_user


def _request(headers: dict[str, str]) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/chat/completions",
            "headers": [
                (key.lower().encode("ascii"), value.encode("ascii"))
                for key, value in headers.items()
            ],
        }
    )


def test_forwarded_header_resolves_user() -> None:
    user_id = resolve_internal_user(
        _request({"x-semanexus-user-id": "user-1"}),
        required=True,
    )

    assert user_id == "user-1"


def test_missing_required_identity_is_rejected() -> None:
    with pytest.raises(HTTPException) as exc_info:
        resolve_internal_user(_request({}), required=True)

    assert exc_info.value.status_code == 401


def test_stateless_request_without_identity_remains_supported() -> None:
    assert resolve_internal_user(_request({}), required=False) is None


def test_unrelated_forwarded_identity_is_not_accepted() -> None:
    with pytest.raises(HTTPException) as exc_info:
        resolve_internal_user(
            _request({"x-other-service-user-id": "user-1"}), required=True
        )
    assert exc_info.value.status_code == 401
