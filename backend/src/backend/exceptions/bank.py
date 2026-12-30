"""Errors about the connection to the banks."""

from backend.exceptions.base import ConflictError, ServiceError


class BankNotConfiguredError(ServiceError):
    """Signal that the settings of Enable Banking are missing."""

    def __init__(self) -> None:
        super().__init__("Bank linking is not set up on the server.")


class BankLinkError(ServiceError):
    """Signal that a bank could not be linked, and the user can start again."""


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
