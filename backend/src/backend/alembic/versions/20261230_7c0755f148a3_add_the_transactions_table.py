"""add the transactions table

Revision ID: 7c0755f148a3
Revises: 66928f522b4b
Create Date: 2026-12-30 19:38:07.511449
"""

import sqlalchemy as sa
from alembic import op

revision: str = "7c0755f148a3"
down_revision: str | None = "66928f522b4b"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "transaction",
        sa.Column("account_id", sa.Uuid(), nullable=True),
        sa.Column("bank_transaction_id", sa.String(), nullable=True),
        sa.Column("booking_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("counterparty", sa.String(), nullable=True),
        sa.Column("category_id", sa.Uuid(), nullable=True),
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
        sa.Column("note", sa.String(), nullable=True),
        sa.Column("is_transfer", sa.Boolean(), nullable=False),
        sa.Column("transfer_pair_id", sa.Uuid(), nullable=True),
        sa.Column("is_tax_payment", sa.Boolean(), nullable=False),
        sa.Column("is_manual", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "NOT is_manual OR bank_transaction_id IS NULL",
            name=op.f("ck_transaction_manual_entry_has_no_bank_id"),
        ),
        sa.CheckConstraint(
            "is_manual OR (account_id IS NOT NULL AND bank_transaction_id IS NOT NULL)",
            name=op.f("ck_transaction_bank_entry_has_ids"),
        ),
        sa.CheckConstraint(
            "is_transfer OR transfer_pair_id IS NULL",
            name=op.f("ck_transaction_only_transfers_have_a_pair"),
        ),
        sa.CheckConstraint(
            "transfer_pair_id <> id",
            name=op.f("ck_transaction_pair_is_another_transaction"),
        ),
        sa.ForeignKeyConstraint(
            ["account_id"], ["account.id"], name=op.f("fk_transaction_account_id")
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["category.id"], name=op.f("fk_transaction_category_id")
        ),
        sa.ForeignKeyConstraint(
            ["transfer_pair_id"],
            ["transaction.id"],
            name=op.f("fk_transaction_transfer_pair_id"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_transaction")),
        sa.UniqueConstraint(
            "account_id",
            "bank_transaction_id",
            name=op.f("uq_transaction_account_id_bank_transaction_id"),
        ),
        sa.UniqueConstraint(
            "transfer_pair_id", name=op.f("uq_transaction_transfer_pair_id")
        ),
    )
    op.create_index(
        op.f("ix_transaction_booking_date"),
        "transaction",
        ["booking_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_transaction_category_id"), "transaction", ["category_id"], unique=False
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_index(op.f("ix_transaction_category_id"), table_name="transaction")
    op.drop_index(op.f("ix_transaction_booking_date"), table_name="transaction")
    op.drop_table("transaction")
