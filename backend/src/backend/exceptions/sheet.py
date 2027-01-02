"""Errors about saving to Google Sheets."""

from enum import StrEnum

from backend.exceptions.base import ServiceError


class SheetReason(StrEnum):
    """Why nothing was saved, as a code for the URL of the frontend."""

    EXPIRED = "expired"
    REFUSED = "refused"
    DISABLED = "disabled"
    UNAVAILABLE = "unavailable"


class SheetError(ServiceError):
    """Signal that the transactions were not saved to Google Sheets."""

    def __init__(self, reason: SheetReason, message: str) -> None:
        super().__init__(message)
        self.reason = reason
