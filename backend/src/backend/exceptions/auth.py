"""Errors about who can use the app."""

from backend.exceptions.base import ServiceError


class AccountNotAllowedError(ServiceError):
    """Signal that the signed-in account can't use the app."""

    def __init__(self) -> None:
        super().__init__("This account can't use the app.")
