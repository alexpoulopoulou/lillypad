"""Categories of transactions."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.account import Scope
from backend.models.base import Base
from backend.models.mixins import PrimaryKeyMixin
from backend.models.month_budget import MonthBudget


class CategoryType(StrEnum):
    """What kind of money a category holds. Fixed and variable are expenses."""

    FIXED = "fixed"
    VARIABLE = "variable"
    INCOME = "income"


class IncomeSource(StrEnum):
    """Where income comes from."""

    EMPLOYER = "employer"
    FREELANCE = "freelance"
    OTHER = "other"


class Category(PrimaryKeyMixin, Base):
    """A category of transactions.

    Attributes:
        default_scope: The scope of new transactions in this category. `None`
            keeps the scope of the account.
        budgets: What is planned for a month, oldest first. Expenses only, and
            they have at least one.
        is_taxable: If a part of the income is set aside for tax. Income only.
        income_source: Where the income comes from. Income only.
    """

    __tablename__ = "category"
    __table_args__ = (
        CheckConstraint("type = 'income' OR NOT is_taxable", name="tax_is_for_income"),
        CheckConstraint(
            "(type = 'income') = (income_source IS NOT NULL)",
            name="source_is_for_income",
        ),
    )

    name: Mapped[str] = mapped_column(unique=True)
    type: Mapped[CategoryType]
    default_scope: Mapped[Scope | None]
    is_taxable: Mapped[bool] = mapped_column(default=False)
    income_source: Mapped[IncomeSource | None]

    budgets: Mapped[list[MonthBudget]] = relationship(
        order_by=MonthBudget.month, cascade="all, delete-orphan", lazy="selectin"
    )

    def budget_in(self, month: date) -> int | None:
        """Return what is planned for a month. `None` for income.

        A month without a budget of its own has the one of the month before. The
        months before the first budget have that one.

        Args:
            month: The first day of the calendar month.
        """
        budgets = sorted(self.budgets, key=lambda budget: budget.month)
        if not budgets:
            return None
        earlier = [budget for budget in budgets if budget.month <= month]
        return (earlier[-1] if earlier else budgets[0]).amount


@dataclass(frozen=True)
class CategoryData:
    """The values of a category.

    Attributes:
        monthly_budget: The planned amount for a month. Expenses only.
        budget_month: The first day of the calendar month that the budget is for.
            `None` for the running month. Variable expenses only, because fixed
            ones are the same every month.
    """

    name: str
    type: CategoryType
    default_scope: Scope | None = None
    monthly_budget: int | None = None
    budget_month: date | None = None
    is_taxable: bool = False
    income_source: IncomeSource | None = None
