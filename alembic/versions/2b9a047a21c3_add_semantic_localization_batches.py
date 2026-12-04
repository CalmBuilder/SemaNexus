# SPDX-License-Identifier: Apache-2.0

"""Add reviewable semantic localization batches."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "2b9a047a21c3"
down_revision = "93ba8e1ed7a0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "semantic_localization_batch",
        sa.Column(
            "id",
            sa.Text(),
            server_default=sa.text("gen_random_uuid()::text"),
            nullable=False,
        ),
        sa.Column("table_id", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column(
            "created",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "status", sa.Text(), server_default=sa.text("'preview'"), nullable=False
        ),
        sa.Column("receipt", postgresql.JSONB(), nullable=False),
        sa.CheckConstraint(
            "status IN ('preview', 'applied', 'rolled_back')", name="status_value"
        ),
        sa.ForeignKeyConstraint(["table_id"], ["catalog_table.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_semantic_localization_batch_table_created",
        "semantic_localization_batch",
        ["table_id", "created"],
    )


def downgrade() -> None:
    op.drop_table("semantic_localization_batch")
