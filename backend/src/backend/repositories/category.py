"""Queries on the categories."""

from collections.abc import Sequence

from sqlalchemy import select

from backend.models import Category
from backend.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    """Repository of the categories."""

    model = Category

    def list_all(self) -> Sequence[Category]:
        """Return every category by name."""
        return self.session.scalars(select(Category).order_by(Category.name)).all()
