"""Errors about the connection to the banks."""

from enum import StrEnum

from backend.exceptions.base import ConflictError, ServiceError


class BankNotConfiguredError(ServiceError):
    """Signal that the settings of Enable Banking are missing."""

    def __init__(self) -> None:
        super().__init__("Bank linking is not set up on the server.")


class BankLinkReason(StrEnum):
    """Why a bank could not be linked, as a code for the URL of the frontend."""

    EXPIRED = "expired"
    REFUSED = "refused"
    NO_ACCOUNT = "no_account"


class BankLinkError(ServiceError):
    """Signal that a bank could not be linked, and the user can start again."""

    def __init__(self, reason: BankLinkReason, message: str) -> None:
        super().__init__(message)
        self.reason = reason


class BankConnectionError(ServiceError):
    """Signal that Enable Banking, or the bank behind it, did not do its part."""


class BankConsentEndedError(BankConnectionError):
    """Signal that the consent to read a bank has ended."""

    def __init__(self) -> None:
        super().__init__("The consent for this bank has ended. Link it again.")


class BankRateLimitError(BankConnectionError):
    """Signal that the bank doesn't allow more requests for now."""

    def __init__(self) -> None:
        super().__init__(
            "The bank doesn't allow more requests now. Try again in 6 hours."
        )


class SyncRunningError(ConflictError):
    """Signal that a sync can't start, because another one is running."""

    def __init__(self) -> None:
        super().__init__("A sync is already running.")
