"""Categories of transactions."""

from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.account import Scope
from backend.models.base import Base
from backend.models.fields import Cents
from backend.models.mixins import PrimaryKeyMixin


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
        monthly_budget: The planned amount for a month. Expenses only.
        is_taxable: If a part of the income is set aside for tax. Income only.
        income_source: Where the income comes from. Income only.
    """

    __tablename__ = "category"
    __table_args__ = (
        CheckConstraint(
            "(type = 'income') = (monthly_budget IS NULL)",
            name="budget_is_for_expenses",
        ),
        CheckConstraint("monthly_budget >= 0", name="budget_is_not_negative"),
        CheckConstraint("type = 'income' OR NOT is_taxable", name="tax_is_for_income"),
        CheckConstraint(
            "(type = 'income') = (income_source IS NOT NULL)",
            name="source_is_for_income",
        ),
    )

    name: Mapped[str] = mapped_column(unique=True)
    type: Mapped[CategoryType]
    default_scope: Mapped[Scope | None]
    monthly_budget: Mapped[Cents | None]
    is_taxable: Mapped[bool] = mapped_column(default=False)
    income_source: Mapped[IncomeSource | None]


@dataclass(frozen=True)
class CategoryData:
    """The values of a category. The field names are the ones of `Category`."""

    name: str
    type: CategoryType
    default_scope: Scope | None = None
    monthly_budget: int | None = None
    is_taxable: bool = False
    income_source: IncomeSource | None = None
