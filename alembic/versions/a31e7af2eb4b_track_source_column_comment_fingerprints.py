# SPDX-License-Identifier: Apache-2.0

"""Track source column comment fingerprints

Revision ID: a31e7af2eb4b
Revises: a6c1e9d4f203
Create Date: 2026-12-30 13:25:15.974878

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a31e7af2eb4b"
down_revision: Union[str, Sequence[str], None] = "a6c1e9d4f203"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "catalog_column_comment",
        sa.Column("column_id", sa.Text(), nullable=False),
        sa.Column("digest", sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(
            ["column_id"],
            ["catalog_column.id"],
            name=op.f("fk_catalog_column_comment_column_id_catalog_column"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("column_id", name=op.f("pk_catalog_column_comment")),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("catalog_column_comment")
