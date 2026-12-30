"""add the categorisation rules table

Revision ID: 5d53cfa1292c
Revises: 3938620bc7df
Create Date: 2026-12-30 19:40:29.330259
"""

import sqlalchemy as sa
from alembic import op

revision: str = "5d53cfa1292c"
down_revision: str | None = "3938620bc7df"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "rule",
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column(
            "field",
            sa.Enum(
                "any",
                "description",
                "counterparty",
                name="rulefield",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("pattern", sa.String(), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=False),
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
            nullable=True,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "trim(pattern) <> ''", name=op.f("ck_rule_pattern_is_not_empty")
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["category.id"], name=op.f("fk_rule_category_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rule")),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_table("rule")
