"""add the last sync of accounts

Revision ID: 768cfb3e169c
Revises: 5468b761a063
Create Date: 2026-12-30 20:44:19.478736
"""

import sqlalchemy as sa
from alembic import op

revision: str = "768cfb3e169c"
down_revision: str | None = "5468b761a063"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.add_column(
        "account",
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_column("account", "last_synced_at")
