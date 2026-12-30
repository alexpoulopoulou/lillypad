"""Errors about transactions."""

from backend.exceptions.base import NotFoundError


class TransactionNotFoundError(NotFoundError):
    """Signal that a transaction does not exist."""

    def __init__(self) -> None:
        super().__init__("Transaction")
