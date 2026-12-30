"""Queries on the budget overrides."""

from backend.models import BudgetOverride
from backend.repositories.base import BaseRepository


class BudgetOverrideRepository(BaseRepository[BudgetOverride]):
    """Repository of the budget overrides."""

    model = BudgetOverride
