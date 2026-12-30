"""record the transaction fields set by hand

Revision ID: b74146f8f51c
Revises: b9def6c092c7
Create Date: 2026-12-30 20:17:15.818244
"""

import sqlalchemy as sa
from alembic import op

revision: str = "b74146f8f51c"
down_revision: str | None = "b9def6c092c7"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Apply the change."""
    op.add_column(
        "transaction",
        sa.Column(
            "hand_set_fields", sa.ARRAY(sa.Text()), server_default="{}", nullable=False
        ),
    )


def downgrade() -> None:
    """Undo the change."""
    op.drop_column("transaction", "hand_set_fields")
