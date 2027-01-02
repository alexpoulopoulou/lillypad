"""add the category groups

Revision ID: 9a4c6e1f27d8
Revises: e7b25f90c6d3
Create Date: 2027-01-02 18:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision: str = "9a4c6e1f27d8"
down_revision: str | None = "e7b25f90c6d3"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.create_table(
        "category_group",
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_category_group")),
        sa.UniqueConstraint("name", name=op.f("uq_category_group_name")),
    )
    op.add_column("category", sa.Column("group_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_category_group_id"),
        "category",
        "category_group",
        ["group_id"],
        ["id"],
    )
    op.create_check_constraint(
        op.f("ck_category_group_is_for_expenses"),
        "category",
        "type <> 'income' OR group_id IS NULL",
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_constraint(op.f("ck_category_group_is_for_expenses"), "category")
    op.drop_constraint(op.f("fk_category_group_id"), "category")
    op.drop_column("category", "group_id")
    op.drop_table("category_group")
