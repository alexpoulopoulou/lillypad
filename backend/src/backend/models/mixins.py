"""Columns that several tables share."""

from uuid import UUID, uuid7

from sqlalchemy.orm import Mapped, mapped_column


class PrimaryKeyMixin:
    """Adds an ID that the app makes. New rows get higher IDs."""

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
