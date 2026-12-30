"""Routes of the transactions."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from backend.api.deps import TransactionServiceDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import TransactionNotFoundError
from backend.models.transaction_schemas import (
    TransactionChange,
    TransactionFilter,
    TransactionItem,
    TransactionPage,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])

error_statuses: ErrorStatuses = {TransactionNotFoundError: 404}


@router.get("")
def list_transactions(
    service: TransactionServiceDep, filters: Annotated[TransactionFilter, Query()]
) -> TransactionPage:
    """Return one page of transactions, newest first."""
    return service.list_page(filters)


@router.patch("/{transaction_id}")
def change_transaction(
    service: TransactionServiceDep, transaction_id: UUID, change: TransactionChange
) -> TransactionItem:
    """Change the fields of a transaction that are in the request."""
    return service.change(transaction_id, change)
