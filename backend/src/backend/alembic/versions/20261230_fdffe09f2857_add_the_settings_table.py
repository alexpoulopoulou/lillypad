"""add the settings table

Revision ID: fdffe09f2857
Revises: 5d53cfa1292c
Create Date: 2026-12-30 19:40:53.397564
"""

import sqlalchemy as sa
from alembic import op

revision: str = "fdffe09f2857"
down_revision: str | None = "5d53cfa1292c"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "setting",
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_setting")),
        sa.UniqueConstraint("key", name=op.f("uq_setting_key")),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("setting")
