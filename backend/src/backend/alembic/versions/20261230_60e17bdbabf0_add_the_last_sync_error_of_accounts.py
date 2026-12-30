"""add the last sync error of accounts

Revision ID: 60e17bdbabf0
Revises: 768cfb3e169c
Create Date: 2026-12-30 20:44:56.618173
"""

import sqlalchemy as sa
from alembic import op

revision: str = "60e17bdbabf0"
down_revision: str | None = "768cfb3e169c"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.add_column("account", sa.Column("last_sync_error", sa.String(), nullable=True))


def downgrade() -> None:
    """Undo the change."""
    op.drop_column("account", "last_sync_error")
