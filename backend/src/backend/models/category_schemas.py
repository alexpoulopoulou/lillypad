"""Requests and responses about categories."""

from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, Field

from backend.models.account import Scope
from backend.models.category import CategoryData, CategoryType, IncomeSource
from backend.models.fields import Amount, AppText
from backend.models.schemas import Schema


class CategoryInput(Schema):
    """All the values of a category.

    Attributes:
        monthly_budget: Expenses need one, and income can't have one.
        is_taxable: Income only.
        income_source: Income needs one, and expenses can't have one.
    """

    model_config = ConfigDict(extra="forbid")

    name: Annotated[AppText, Field(min_length=1)]
    type: CategoryType
    default_scope: Scope | None = None
    monthly_budget: Amount | None = None
    is_taxable: bool = False
    income_source: IncomeSource | None = None

    def to_data(self) -> CategoryData:
        """Return the values in the form that the service works with."""
        return CategoryData(**self.model_dump())


class CategoryItem(Schema):
    """A category."""

    id: UUID
    name: str
    type: CategoryType
    default_scope: Scope | None
    monthly_budget: int | None
    is_taxable: bool
    income_source: IncomeSource | None
