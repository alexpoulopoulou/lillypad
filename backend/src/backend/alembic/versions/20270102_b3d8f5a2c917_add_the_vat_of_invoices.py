"""add the VAT of invoices

Revision ID: b3d8f5a2c917
Revises: 9a4c6e1f27d8
Create Date: 2027-01-02 21:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision: str = "b3d8f5a2c917"
down_revision: str | None = "9a4c6e1f27d8"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.add_column(
        "category",
        sa.Column("is_vat", sa.Boolean(), server_default="false", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_category_vat_is_an_expense"),
        "category",
        "type <> 'income' OR NOT is_vat",
    )
    op.create_index(
        "ix_category_is_vat",
        "category",
        ["is_vat"],
        unique=True,
        postgresql_where=sa.text("is_vat"),
    )
    op.create_table(
        "invoice_vat",
        sa.Column("transaction_id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("payment_id", sa.Uuid(), nullable=True),
        sa.Column("paid_amount", sa.BigInteger(), nullable=True),
        sa.CheckConstraint(
            "amount > 0", name=op.f("ck_invoice_vat_amount_is_above_zero")
        ),
        sa.CheckConstraint(
            "(payment_id IS NULL) = (paid_amount IS NULL)",
            name=op.f("ck_invoice_vat_paid_has_an_amount"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["category.id"],
            name=op.f("fk_invoice_vat_category_id"),
        ),
        sa.ForeignKeyConstraint(
            ["payment_id"],
            ["transaction.id"],
            name=op.f("fk_invoice_vat_payment_id"),
        ),
        sa.ForeignKeyConstraint(
            ["transaction_id"],
            ["transaction.id"],
            name=op.f("fk_invoice_vat_transaction_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("transaction_id", name=op.f("pk_invoice_vat")),
    )
    op.create_index(op.f("ix_invoice_vat_payment_id"), "invoice_vat", ["payment_id"])


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("invoice_vat")
    op.drop_index("ix_category_is_vat", "category")
    op.drop_constraint(op.f("ck_category_vat_is_an_expense"), "category")
    op.drop_column("category", "is_vat")
