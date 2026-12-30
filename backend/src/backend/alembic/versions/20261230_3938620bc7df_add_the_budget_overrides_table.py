"""add the budget overrides table

Revision ID: 3938620bc7df
Revises: 771ceeca4a9d
Create Date: 2026-12-30 19:39:20.013556
"""

import sqlalchemy as sa
from alembic import op

revision: str = "3938620bc7df"
down_revision: str | None = "771ceeca4a9d"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "budget_override",
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "amount >= 0", name=op.f("ck_budget_override_amount_is_not_negative")
        ),
        sa.CheckConstraint(
            "extract(day from month) = 1",
            name=op.f("ck_budget_override_month_is_a_first_day"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["category.id"],
            name=op.f("fk_budget_override_category_id"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_budget_override")),
        sa.UniqueConstraint(
            "category_id", "month", name=op.f("uq_budget_override_category_id_month")
        ),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("budget_override")
