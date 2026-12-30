"""Consents for reading from the banks."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.models.mixins import PrimaryKeyMixin


class BankSessionStatus(StrEnum):
    """The state of a consent."""

    ACTIVE = "active"
    EXPIRED = "expired"
    CLOSED = "closed"


class BankSession(PrimaryKeyMixin, Base):
    """The consent to read the accounts of one bank.

    Attributes:
        provider_session_id: The ID that Enable Banking gives to the session.
        valid_until: When the consent expires, and the bank must be linked again.
    """

    __tablename__ = "bank_session"

    provider_session_id: Mapped[str] = mapped_column(unique=True)
    bank: Mapped[str]
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[BankSessionStatus] = mapped_column(default=BankSessionStatus.ACTIVE)
