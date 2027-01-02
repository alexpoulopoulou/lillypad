"""Queries on the categories."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select, update

from backend.models import Category
from backend.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    """Repository of the categories."""

    model = Category

    def list_all(self) -> Sequence[Category]:
        """Return every category by name."""
        return self.session.scalars(select(Category).order_by(Category.name)).all()

    def remove_group(self, group_id: UUID) -> None:
        """Take every category out of a group."""
        self.session.execute(
            update(Category).where(Category.group_id == group_id).values(group_id=None)
        )
