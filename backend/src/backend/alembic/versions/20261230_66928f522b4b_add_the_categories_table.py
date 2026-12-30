"""add the categories table

Revision ID: 66928f522b4b
Revises: 8a5a6d417fc7
Create Date: 2026-12-30 19:37:14.390485
"""

import sqlalchemy as sa
from alembic import op

revision: str = "66928f522b4b"
down_revision: str | None = "8a5a6d417fc7"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "category",
        sa.Column("name", sa.String(), nullable=False),
        sa.Column(
            "type",
            sa.Enum(
                "fixed",
                "variable",
                "income",
                name="categorytype",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column(
            "default_scope",
            sa.Enum(
                "business",
                "private",
                name="scope",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=True,
        ),
        sa.Column("monthly_budget", sa.BigInteger(), nullable=True),
        sa.Column("is_taxable", sa.Boolean(), nullable=False),
        sa.Column(
            "income_source",
            sa.Enum(
                "employer",
                "freelance",
                "other",
                name="incomesource",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=True,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "(type = 'income') = (income_source IS NOT NULL)",
            name=op.f("ck_category_source_is_for_income"),
        ),
        sa.CheckConstraint(
            "(type = 'income') = (monthly_budget IS NULL)",
            name=op.f("ck_category_budget_is_for_expenses"),
        ),
        sa.CheckConstraint(
            "type = 'income' OR NOT is_taxable",
            name=op.f("ck_category_tax_is_for_income"),
        ),
        sa.CheckConstraint(
            "monthly_budget >= 0", name=op.f("ck_category_budget_is_not_negative")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_category")),
        sa.UniqueConstraint("name", name=op.f("uq_category_name")),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("category")
