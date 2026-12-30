"""Bank accounts."""

from enum import StrEnum

from sqlalchemy import String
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
    """

    __tablename__ = "account"

    name: Mapped[str]
    bank: Mapped[str]
    scope: Mapped[Scope]
    currency: Mapped[str] = mapped_column(String(3), default="EUR")
    bank_account_id: Mapped[str | None] = mapped_column(unique=True)
