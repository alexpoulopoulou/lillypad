"""Requests and responses about categories."""

from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, Field

from backend.models.account import Scope
from backend.models.category import CategoryData, CategoryType, IncomeSource
from backend.models.category_group_schemas import CategoryGroupItem
from backend.models.fields import Amount, AppDate, AppText
from backend.models.schemas import Schema


class CategoryInput(Schema):
    """All the values of a category.

    Attributes:
        group_id: The group that it belongs to, if any. Expenses only.
        monthly_budget: Expenses need one, and income can't have one. It counts
            from the running month on.
        budget_month: The first day of another month that the budget is for.
            Variable expenses only.
        is_taxable: Income only.
        income_source: Income needs one, and expenses can't have one.
    """

    model_config = ConfigDict(extra="forbid")

    name: Annotated[AppText, Field(min_length=1)]
    type: CategoryType
    group_id: UUID | None = None
    default_scope: Scope | None = None
    monthly_budget: Amount | None = None
    budget_month: AppDate | None = None
    is_taxable: bool = False
    income_source: IncomeSource | None = None

    def to_data(self) -> CategoryData:
        """Return the values in the form that the service works with."""
        return CategoryData(**self.model_dump())


class BudgetItem(Schema):
    """What is planned for a month, and until the next item.

    Attributes:
        month: The first day of the calendar month that names the month.
    """

    month: date
    amount: int


class CategoryItem(Schema):
    """A category.

    Attributes:
        budgets: What is planned, oldest first. The months before the first one
            have its amount too. Empty for income.
        is_vat: If it holds the VAT of invoices. At most one expense does.
    """

    id: UUID
    name: str
    type: CategoryType
    group: CategoryGroupItem | None
    default_scope: Scope | None
    budgets: list[BudgetItem]
    is_taxable: bool
    income_source: IncomeSource | None
    is_vat: bool


class PlannedVat(Schema):
    """The VAT of the invoices of a month, which is planned on top of the budget.

    Attributes:
        month: The first day of the calendar month that names the month.
    """

    category_id: UUID
    month: date
    amount: int
