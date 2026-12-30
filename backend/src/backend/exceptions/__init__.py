"""Errors that services raise. They know nothing about HTTP."""

from backend.exceptions.auth import AccountNotAllowedError
from backend.exceptions.base import (
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from backend.exceptions.category import (
    CategoryNameTakenError,
    CategoryNotFoundError,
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
    "CategoryNameTakenError",
    "CategoryNotFoundError",
    "ConflictError",
    "NotFoundError",
    "ServiceError",
    "TransactionNotFoundError",
    "ValidationError",
]
