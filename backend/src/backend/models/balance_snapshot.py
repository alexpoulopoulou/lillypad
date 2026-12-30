"""Balances of the accounts over time."""

import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.models.fields import Cents
from backend.models.mixins import PrimaryKeyMixin


class BalanceSnapshot(PrimaryKeyMixin, Base):
    """The balance of an account on one day."""

    __tablename__ = "balance_snapshot"
    __table_args__ = (UniqueConstraint("account_id", "date"),)

    account_id: Mapped[UUID] = mapped_column(ForeignKey("account.id"))
    date: Mapped[datetime.date]
    amount: Mapped[Cents]
