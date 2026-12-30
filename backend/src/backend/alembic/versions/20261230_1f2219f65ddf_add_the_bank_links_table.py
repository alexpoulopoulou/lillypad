"""add the bank links table

Revision ID: 1f2219f65ddf
Revises: b74146f8f51c
Create Date: 2026-12-30 20:39:02.060326
"""

import sqlalchemy as sa
from alembic import op

revision: str = "1f2219f65ddf"
down_revision: str | None = "b74146f8f51c"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "bank_link",
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bank_link")),
        sa.UniqueConstraint("state", name=op.f("uq_bank_link_state")),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("bank_link")
