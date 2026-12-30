"""Queries on the categories."""

from backend.models import Category
from backend.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    """Repository of the categories."""

    model = Category
