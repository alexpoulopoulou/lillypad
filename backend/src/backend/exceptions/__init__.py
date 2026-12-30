"""Errors that services raise. They know nothing about HTTP."""

from backend.exceptions.auth import AccountNotAllowedError
from backend.exceptions.base import (
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from backend.exceptions.transaction import TransactionNotFoundError

__all__ = [
    "AccountNotAllowedError",
    "ConflictError",
    "NotFoundError",
    "ServiceError",
    "TransactionNotFoundError",
    "ValidationError",
]
