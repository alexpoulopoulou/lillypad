"""Routes of the transactions."""

from typing import Annotated

from fastapi import APIRouter, Query

from backend.api.deps import TransactionServiceDep
from backend.models.transaction_schemas import TransactionFilter, TransactionPage

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("")
def list_transactions(
    service: TransactionServiceDep, filters: Annotated[TransactionFilter, Query()]
) -> TransactionPage:
    """Return one page of transactions, newest first."""
    return service.list_page(filters)
