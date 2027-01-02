"""add the past budgets table

Revision ID: c41d7e0a95b2
Revises: 60e17bdbabf0
Create Date: 2027-01-02 12:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision: str = "c41d7e0a95b2"
down_revision: str | None = "60e17bdbabf0"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "past_budget",
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("end_month", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "amount >= 0", name=op.f("ck_past_budget_amount_is_not_negative")
        ),
        sa.CheckConstraint(
            "extract(day from end_month) = 1",
            name=op.f("ck_past_budget_month_is_a_first_day"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["category.id"], name=op.f("fk_past_budget_category_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_past_budget")),
        sa.UniqueConstraint(
            "category_id",
            "end_month",
            name=op.f("uq_past_budget_category_id_end_month"),
        ),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("past_budget")
