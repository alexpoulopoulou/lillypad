"""Errors that services raise. They know nothing about HTTP."""

from backend.exceptions.base import (
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)

__all__ = ["ConflictError", "NotFoundError", "ServiceError", "ValidationError"]
