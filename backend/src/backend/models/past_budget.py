"""Budgets that categories had before they were changed."""

import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.models.fields import Cents
from backend.models.mixins import PrimaryKeyMixin


class PastBudget(PrimaryKeyMixin, Base):
    """The usual budget of a category in the months before a change.

    It counts back to the change before it, or else for every earlier month. The
    category itself has the budget from the last change on.

    Attributes:
        end_month: The first month that it doesn't count for any more. Like the
            month of an override, it is the first day of a calendar month.
    """

    __tablename__ = "past_budget"
    __table_args__ = (
        UniqueConstraint("category_id", "end_month"),
        CheckConstraint("extract(day from end_month) = 1", name="month_is_a_first_day"),
        CheckConstraint("amount >= 0", name="amount_is_not_negative"),
    )

    category_id: Mapped[UUID] = mapped_column(ForeignKey("category.id"))
    end_month: Mapped[datetime.date]
    amount: Mapped[Cents]
