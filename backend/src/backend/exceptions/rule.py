"""Errors about categorisation rules."""

from backend.exceptions.base import NotFoundError


class RuleNotFoundError(NotFoundError):
    """Signal that a rule does not exist."""

    def __init__(self) -> None:
        super().__init__("Rule")
