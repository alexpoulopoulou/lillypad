"""Queries on the categorisation rules."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select

from backend.models import Rule
from backend.repositories.base import BaseRepository


class RuleRepository(BaseRepository[Rule]):
    """Repository of the categorisation rules."""

    model = Rule

    def list_by_priority(self) -> Sequence[Rule]:
        """Return every rule, in the order to try them.

        Rules with the same priority keep the order in which they were added.
        """
        return self.session.scalars(select(Rule).order_by(Rule.priority, Rule.id)).all()

    def delete_of_category(self, category_id: UUID) -> None:
        """Delete the rules of a category."""
        self.session.execute(delete(Rule).where(Rule.category_id == category_id))
