"""Lists and changes the transactions."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import TransactionNotFoundError, ValidationError
from backend.models import Category, Transaction
from backend.models.transaction_schemas import (
    TransactionChange,
    TransactionFilter,
    TransactionItem,
    TransactionPage,
)
from backend.repositories.category import CategoryRepository
from backend.repositories.transaction import TransactionRepository


class TransactionService:
    """Lists and changes the transactions."""

    def __init__(
        self,
        session: Session,
        transactions: TransactionRepository,
        categories: CategoryRepository,
    ) -> None:
        self.session = session
        self.transactions = transactions
        self.categories = categories

    def list_page(self, filters: TransactionFilter) -> TransactionPage:
        """Return one page of the transactions that match every filter."""
        items, total = self.transactions.search(filters)
        return TransactionPage(
            items=[TransactionItem.model_validate(item) for item in items], total=total
        )

    def change(
        self, transaction_id: UUID, change: TransactionChange
    ) -> TransactionItem:
        """Change a transaction, and remember which fields were set by hand.

        A new category also sets its default scope, unless the scope was ever
        set by hand.

        Raises:
            TransactionNotFoundError: If the transaction does not exist.
            ValidationError: If the category does not exist.
        """
        item = self._get(transaction_id)
        values = change.model_dump(exclude_unset=True)
        if change.category_id is not None:
            category = self._get_category(change.category_id)
            is_scope_set = "scope" in values or "scope" in item.hand_set_fields
            if category.default_scope is not None and not is_scope_set:
                item.scope = category.default_scope
        if change.is_transfer is False:
            self._separate(item)
        for name, value in values.items():
            setattr(item, name, value)
        item.hand_set_fields = sorted({*item.hand_set_fields, *values})
        self.transactions.save(item)
        self.session.commit()
        return TransactionItem.model_validate(item)

    def _get(self, transaction_id: UUID) -> Transaction:
        item = self.transactions.get_by_id(transaction_id)
        if item is None:
            raise TransactionNotFoundError
        return item

    def _get_category(self, category_id: UUID) -> Category:
        category = self.categories.get_by_id(category_id)
        if category is None:
            raise ValidationError("The category does not exist.")
        return category

    def _separate(self, item: Transaction) -> None:
        """Undo the pair of a transfer.

        The other side was only a transfer because of this one, so it stops
        being one too, unless that was set by hand.
        """
        if item.transfer_pair_id is None:
            return
        other = self.transactions.get_by_id(item.transfer_pair_id)
        item.transfer_pair_id = None
        if other is not None:
            other.transfer_pair_id = None
            if "is_transfer" not in other.hand_set_fields:
                other.is_transfer = False
