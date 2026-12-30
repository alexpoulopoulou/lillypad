"""Bank accounts."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.models.mixins import PrimaryKeyMixin


class Scope(StrEnum):
    """What money is for. Every metric can be split by it."""

    BUSINESS = "business"
    PRIVATE = "private"


class Account(PrimaryKeyMixin, Base):
    """A bank account.

    Attributes:
        currency: The code of the currency, such as EUR.
        bank_account_id: The ID that the bank connection gives to the account.
            `None` until the account is linked.
            It is a new one after each link.
        identification_hash: The ID that stays the same after each link.
        bank_session_id: The consent that the account is read with.
        last_synced_at: When the last successful sync started.
        last_sync_error: Why the last sync failed. `None` if it worked.
    """

    __tablename__ = "account"

    name: Mapped[str]
    bank: Mapped[str]
    scope: Mapped[Scope]
    currency: Mapped[str] = mapped_column(String(3), default="EUR")
    bank_account_id: Mapped[str | None] = mapped_column(unique=True)
    identification_hash: Mapped[str | None] = mapped_column(unique=True)
    bank_session_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("bank_session.id", ondelete="SET NULL")
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_sync_error: Mapped[str | None]
