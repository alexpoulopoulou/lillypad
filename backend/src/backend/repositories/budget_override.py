"""Queries on the budget overrides."""

from collections.abc import Sequence
from datetime import date
from uuid import UUID

from sqlalchemy import delete, select

from backend.models import BudgetOverride
from backend.repositories.base import BaseRepository


class BudgetOverrideRepository(BaseRepository[BudgetOverride]):
    """Repository of the budget overrides."""

    model = BudgetOverride

    def list_between(
        self, first_month: date, last_month: date
    ) -> Sequence[BudgetOverride]:
        """Return the overrides from one calendar month to another."""
        statement = select(BudgetOverride).where(
            BudgetOverride.month.between(first_month, last_month)
        )
        return self.session.scalars(statement).all()

    def delete_of_category(self, category_id: UUID) -> None:
        """Delete the overrides of a category."""
        self.session.execute(
            delete(BudgetOverride).where(BudgetOverride.category_id == category_id)
        )
