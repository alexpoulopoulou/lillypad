"""add the balance snapshots table

Revision ID: 771ceeca4a9d
Revises: 7c0755f148a3
Create Date: 2026-12-30 19:38:56.067051
"""

import sqlalchemy as sa
from alembic import op

revision: str = "771ceeca4a9d"
down_revision: str | None = "7c0755f148a3"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "balance_snapshot",
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["account_id"], ["account.id"], name=op.f("fk_balance_snapshot_account_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_balance_snapshot")),
        sa.UniqueConstraint(
            "account_id", "date", name=op.f("uq_balance_snapshot_account_id_date")
        ),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("balance_snapshot")
