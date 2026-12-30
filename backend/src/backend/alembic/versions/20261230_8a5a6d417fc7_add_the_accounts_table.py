"""add the accounts table

Revision ID: 8a5a6d417fc7
Revises: bb0552d6eb3a
Create Date: 2026-12-30 19:36:27.576082
"""

import sqlalchemy as sa
from alembic import op

revision: str = "8a5a6d417fc7"
down_revision: str | None = "bb0552d6eb3a"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "account",
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("bank", sa.String(), nullable=False),
        sa.Column(
            "scope",
            sa.Enum(
                "business",
                "private",
                name="scope",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("bank_account_id", sa.String(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_account")),
        sa.UniqueConstraint("bank_account_id", name=op.f("uq_account_bank_account_id")),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("account")
