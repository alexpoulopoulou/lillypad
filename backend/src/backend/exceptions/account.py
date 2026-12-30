"""Errors about accounts."""

from backend.exceptions.base import NotFoundError


class AccountNotFoundError(NotFoundError):
    """Signal that an account does not exist."""

    def __init__(self) -> None:
        super().__init__("Account")
