# SPDX-License-Identifier: Apache-2.0
"""Keep pending column attribute descriptions out of the active catalog."""

from alembic import op
import sqlalchemy as sa

revision = "11c7b8ff42d2"
down_revision = "a31e7af2eb4b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "column_attribute_draft",
        sa.Column(
            "attribute_id",
            sa.Text(),
            sa.ForeignKey("column_attribute.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("revision", sa.Text(), nullable=False),
        sa.Column("context", sa.LargeBinary(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("column_attribute_draft")
