"""Budgets that differ in one month."""

import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.models.fields import Cents
from backend.models.mixins import PrimaryKeyMixin


class BudgetOverride(PrimaryKeyMixin, Base):
    """The budget of a category in one month, in place of its usual budget.

    Attributes:
        month: The first day of the calendar month that the month is named
            after. It doesn't depend on the month start day, so an override
            stays with its month when that setting changes.
    """

    __tablename__ = "budget_override"
    __table_args__ = (
        UniqueConstraint("category_id", "month"),
        CheckConstraint("extract(day from month) = 1", name="month_is_a_first_day"),
        CheckConstraint("amount >= 0", name="amount_is_not_negative"),
    )

    category_id: Mapped[UUID] = mapped_column(ForeignKey("category.id"))
    month: Mapped[datetime.date]
    amount: Mapped[Cents]
