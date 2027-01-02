"""Queries on the groups of categories."""

from collections.abc import Sequence

from sqlalchemy import select

from backend.models import CategoryGroup
from backend.repositories.base import BaseRepository


class CategoryGroupRepository(BaseRepository[CategoryGroup]):
    """Repository of the groups of categories."""

    model = CategoryGroup

    def list_all(self) -> Sequence[CategoryGroup]:
        """Return every group by name."""
        query = select(CategoryGroup).order_by(CategoryGroup.name)
        return self.session.scalars(query).all()
