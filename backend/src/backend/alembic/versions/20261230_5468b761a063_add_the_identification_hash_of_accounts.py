"""add the identification hash of accounts

Revision ID: 5468b761a063
Revises: 1f2219f65ddf
Create Date: 2026-12-30 20:39:48.512742
"""

import sqlalchemy as sa
from alembic import op

revision: str = "5468b761a063"
down_revision: str | None = "1f2219f65ddf"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.add_column(
        "account", sa.Column("identification_hash", sa.String(), nullable=True)
    )
    op.create_unique_constraint(
        op.f("uq_account_identification_hash"), "account", ["identification_hash"]
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_constraint(
        op.f("uq_account_identification_hash"), "account", type_="unique"
    )
    op.drop_column("account", "identification_hash")
