"""mark what was taken out as cash

Revision ID: d5f1b7c3e826
Revises: b3d8f5a2c917
Create Date: 2027-01-02 23:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision: str = "d5f1b7c3e826"
down_revision: str | None = "b3d8f5a2c917"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.add_column(
        "transaction",
        sa.Column("is_cash", sa.Boolean(), server_default="false", nullable=False),
    )
    # Without a pair, only a withdrawal became a transfer by itself.
    op.execute("""
        update transaction set is_cash = true
        where is_transfer and transfer_pair_id is null and not is_manual
        and not 'is_transfer' = any(hand_set_fields)
        """)
    op.create_check_constraint(
        op.f("ck_transaction_cash_is_a_transfer_of_an_account"),
        "transaction",
        "NOT is_cash OR (is_transfer AND account_id IS NOT NULL"
        " AND transfer_pair_id IS NULL)",
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_constraint(
        op.f("ck_transaction_cash_is_a_transfer_of_an_account"), "transaction"
    )
    op.drop_column("transaction", "is_cash")
