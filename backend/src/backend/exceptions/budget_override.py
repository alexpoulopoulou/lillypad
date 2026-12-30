"""Errors about budget overrides."""

from backend.exceptions.base import NotFoundError


class BudgetOverrideNotFoundError(NotFoundError):
    """Signal that a category has no other budget in a month."""

    def __init__(self) -> None:
        super().__init__("Budget override")
