"""Lists the transactions."""

from backend.models.transaction_schemas import (
    TransactionFilter,
    TransactionItem,
    TransactionPage,
)
from backend.repositories.transaction import TransactionRepository


class TransactionService:
    """Lists the transactions."""

    def __init__(self, transactions: TransactionRepository) -> None:
        self.transactions = transactions

    def list_page(self, filters: TransactionFilter) -> TransactionPage:
        """Return one page of the transactions that match every filter."""
        items, total = self.transactions.search(filters)
        return TransactionPage(
            items=[TransactionItem.model_validate(item) for item in items], total=total
        )
