"""Errors that services raise. They know nothing about HTTP."""

from backend.exceptions.auth import AccountNotAllowedError
from backend.exceptions.base import (
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)

__all__ = [
    "AccountNotAllowedError",
    "ConflictError",
    "NotFoundError",
    "ServiceError",
    "ValidationError",
]
