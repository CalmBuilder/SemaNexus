"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : 8d94b61ac2f0_merge_term_generation_and_conversation_.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Merge term generation and conversation heads

Revision ID: 8d94b61ac2f0
Revises: a7c3e9f1d204, e7a3d5c19f42
Create Date: 2026-11-25 11:27:09.888710

"""

revision: str = "8d94b61ac2f0"
down_revision: tuple[str, str] = ("a7c3e9f1d204", "e7a3d5c19f42")
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def upgrade() -> None:
    """Join the two heads without changing the schema."""


def downgrade() -> None:
    """Restore the separate heads without changing the schema."""
