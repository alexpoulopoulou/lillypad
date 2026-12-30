"""Manages the budgets that differ in one month."""

from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import (
    BudgetOverrideNotFoundError,
    CategoryNotFoundError,
    ValidationError,
)
from backend.models import BudgetOverride
from backend.models.budget_override_schemas import BudgetOverrideItem
from backend.repositories.budget_override import BudgetOverrideRepository
from backend.repositories.category import CategoryRepository


class BudgetOverrideService:
    """Manages the budgets that differ in one month.

    A month is given as the first day of the calendar month it is named after.
    """

    def __init__(
        self,
        session: Session,
        overrides: BudgetOverrideRepository,
        categories: CategoryRepository,
    ) -> None:
        self.session = session
        self.overrides = overrides
        self.categories = categories

    def list_all(self) -> list[BudgetOverrideItem]:
        """Return every override, oldest month first."""
        return [_to_item(override) for override in self.overrides.list_all()]

    def set(self, category_id: UUID, month: date, amount: int) -> BudgetOverrideItem:
        """Set the budget of a category in one month.

        Raises:
            CategoryNotFoundError: If the category does not exist.
            ValidationError: If it is an income category, which has no budget.
        """
        category = self.categories.get_by_id(category_id)
        if category is None:
            raise CategoryNotFoundError
        if category.monthly_budget is None:
            raise ValidationError("Income can't have a budget.")
        override = self.overrides.get_of_month(category_id, month)
        if override is None:
            override = BudgetOverride(category_id=category_id, month=month)
        override.amount = amount
        self.overrides.save(override)
        self.session.commit()
        return _to_item(override)

    def remove(self, category_id: UUID, month: date) -> None:
        """Remove an override, so the usual budget counts again.

        Raises:
            BudgetOverrideNotFoundError: If there is none.
        """
        override = self.overrides.get_of_month(category_id, month)
        if override is None:
            raise BudgetOverrideNotFoundError
        self.overrides.delete(override)
        self.session.commit()


def _to_item(override: BudgetOverride) -> BudgetOverrideItem:
    return BudgetOverrideItem(
        category_id=override.category_id,
        year=override.month.year,
        month=override.month.month,
        amount=override.amount,
    )
