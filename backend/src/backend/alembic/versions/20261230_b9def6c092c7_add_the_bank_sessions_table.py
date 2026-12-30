"""add the bank sessions table

Revision ID: b9def6c092c7
Revises: fdffe09f2857
Create Date: 2026-12-30 19:41:37.084492
"""

import sqlalchemy as sa
from alembic import op

revision: str = "b9def6c092c7"
down_revision: str | None = "fdffe09f2857"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "bank_session",
        sa.Column("provider_session_id", sa.String(), nullable=False),
        sa.Column("bank", sa.String(), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "active",
                "expired",
                "closed",
                name="banksessionstatus",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bank_session")),
        sa.UniqueConstraint(
            "provider_session_id", name=op.f("uq_bank_session_provider_session_id")
        ),
    )
    op.add_column("account", sa.Column("bank_session_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_account_bank_session_id"),
        "account",
        "bank_session",
        ["bank_session_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_constraint(
        op.f("fk_account_bank_session_id"), "account", type_="foreignkey"
    )
    op.drop_column("account", "bank_session_id")
    op.drop_table("bank_session")
