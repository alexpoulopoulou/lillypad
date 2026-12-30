"""Errors about transactions."""

from backend.exceptions.base import ConflictError, NotFoundError, ValidationError


class TransactionNotFoundError(NotFoundError):
    """Signal that a transaction does not exist."""

    def __init__(self) -> None:
        super().__init__("Transaction")


class BankDataError(ValidationError):
    """Signal that a change would touch the data that a bank gave."""

    def __init__(self) -> None:
        super().__init__("The data that came from the bank can't change.")


class BankTransactionDeletionError(ConflictError):
    """Signal that a transaction can't be deleted, because it is from a bank."""

    def __init__(self) -> None:
        super().__init__("A transaction that came from a bank can't be deleted.")
