"""Errors that services raise. They know nothing about HTTP."""

from backend.exceptions.account import AccountNotFoundError
from backend.exceptions.auth import AccountNotAllowedError
from backend.exceptions.bank import (
    BankConnectionError,
    BankConsentEndedError,
    BankLinkError,
    BankLinkReason,
    BankNotConfiguredError,
    BankRateLimitError,
    SyncRunningError,
)
from backend.exceptions.base import (
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)
from backend.exceptions.category import (
    CategoryGroupNotFoundError,
    CategoryNameTakenError,
    CategoryNotFoundError,
    GroupNameTakenError,
    VatCategoryInUseError,
)
from backend.exceptions.rule import RuleNotFoundError
from backend.exceptions.transaction import (
    BankDataError,
    BankTransactionDeletionError,
    TransactionNotFoundError,
)

__all__ = [
    "AccountNotAllowedError",
    "AccountNotFoundError",
    "BankConnectionError",
    "BankConsentEndedError",
    "BankDataError",
    "BankLinkError",
    "BankLinkReason",
    "BankNotConfiguredError",
    "BankRateLimitError",
    "BankTransactionDeletionError",
    "CategoryGroupNotFoundError",
    "CategoryNameTakenError",
    "CategoryNotFoundError",
    "ConflictError",
    "GroupNameTakenError",
    "NotFoundError",
    "RuleNotFoundError",
    "ServiceError",
    "SyncRunningError",
    "TransactionNotFoundError",
    "ValidationError",
    "VatCategoryInUseError",
]
