"""Errors that services raise. They know nothing about HTTP."""

from backend.exceptions.auth import AccountNotAllowedError
from backend.exceptions.base import (
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from backend.exceptions.transaction import (
    BankDataError,
    BankTransactionDeletionError,
    TransactionNotFoundError,
)

__all__ = [
    "AccountNotAllowedError",
    "BankDataError",
    "BankTransactionDeletionError",
    "ConflictError",
    "NotFoundError",
    "ServiceError",
    "TransactionNotFoundError",
    "ValidationError",
]
