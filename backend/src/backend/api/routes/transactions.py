"""Routes of the transactions."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import Response

from backend.api.deps import (
    ExportServiceDep,
    TransactionServiceDep,
    VatServiceDep,
)
from backend.api.errors import ErrorStatuses
from backend.exceptions import BankTransactionDeletionError, TransactionNotFoundError
from backend.models.transaction_schemas import (
    ExportFilter,
    NewTransaction,
    TransactionChange,
    TransactionFilter,
    TransactionItem,
    TransactionPage,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])

EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

error_statuses: ErrorStatuses = {
    TransactionNotFoundError: 404,
    BankTransactionDeletionError: 409,
}


@router.get("")
def list_transactions(
    service: TransactionServiceDep, filters: Annotated[TransactionFilter, Query()]
) -> TransactionPage:
    """Return one page of transactions, newest first."""
    return service.list_page(filters)


@router.get(
    "/export",
    response_class=Response,
    responses={
        200: {"content": {EXCEL: {"schema": {"type": "string", "format": "binary"}}}}
    },
)
def export_transactions(
    service: ExportServiceDep, filters: Annotated[ExportFilter, Query()]
) -> Response:
    """Return an Excel file with the transactions, oldest first."""
    name = "lillypad-transactions.xlsx"
    headers = {"Content-Disposition": f'attachment; filename="{name}"'}
    return Response(service.export(filters), headers=headers, media_type=EXCEL)


@router.get("/unpaid-vat")
def list_unpaid_vat(
    service: VatServiceDep, payment_id: UUID | None = None
) -> list[TransactionItem]:
    """Return the income with VAT to pay, newest first.

    With a payment, the income that it covers is there too.
    """
    return service.list_invoices(payment_id)


@router.patch("/{transaction_id}")
def change_transaction(
    service: TransactionServiceDep, transaction_id: UUID, change: TransactionChange
) -> TransactionItem:
    """Change the fields of a transaction that are in the request."""
    return service.change(transaction_id, change)


@router.post("", status_code=201)
def add_transaction(
    service: TransactionServiceDep, new: NewTransaction
) -> TransactionItem:
    """Add a manual entry."""
    return service.add(new)


@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(service: TransactionServiceDep, transaction_id: UUID) -> None:
    """Delete a manual entry."""
    service.delete(transaction_id)
