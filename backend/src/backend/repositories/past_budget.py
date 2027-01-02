"""Queries on the past budgets."""

from collections.abc import Sequence
from datetime import date
from uuid import UUID

from sqlalchemy import delete, select

from backend.models import PastBudget
from backend.repositories.base import BaseRepository


class PastBudgetRepository(BaseRepository[PastBudget]):
    """Repository of the past budgets."""

    model = PastBudget

    def list_since(self, month: date) -> Sequence[PastBudget]:
        """Return what still counted in a calendar month or later, oldest first."""
        statement = (
            select(PastBudget)
            .where(PastBudget.end_month > month)
            .order_by(PastBudget.end_month)
        )
        return self.session.scalars(statement).all()

    def has_change_in(self, category_id: UUID, month: date) -> bool:
        """Tell if the budget of a category already changed in a month."""
        statement = select(PastBudget.id).where(
            PastBudget.category_id == category_id, PastBudget.end_month == month
        )
        return self.session.scalar(statement) is not None

    def delete_of_category(self, category_id: UUID) -> None:
        """Delete the past budgets of a category."""
        self.session.execute(
            delete(PastBudget).where(PastBudget.category_id == category_id)
        )
