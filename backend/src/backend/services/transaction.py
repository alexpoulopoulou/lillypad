"""Lists and changes the transactions."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import (
    BankDataError,
    BankTransactionDeletionError,
    TransactionNotFoundError,
    ValidationError,
)
from backend.models import Category, Transaction
from backend.models.transaction_schemas import (
    NewTransaction,
    TransactionChange,
    TransactionFilter,
    TransactionItem,
    TransactionPage,
    VatChange,
)
from backend.repositories.account import AccountRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.vat import VatService

# They are not columns of the transaction. No rule or sync changes them.
VAT_FIELDS = set(VatChange.model_fields)


class TransactionService:
    """Lists and changes the transactions."""

    def __init__(
        self,
        session: Session,
        transactions: TransactionRepository,
        categories: CategoryRepository,
        accounts: AccountRepository,
        vat: VatService,
    ) -> None:
        self.session = session
        self.transactions = transactions
        self.categories = categories
        self.accounts = accounts
        self.vat = vat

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
            BankDataError: If a bank gave the data that would change.
            ValidationError: If the category does not exist, the amount is
                zero, or the VAT doesn't fit.
        """
        item = self._get(transaction_id)
        values = change.model_dump(exclude_unset=True, exclude=VAT_FIELDS)
        if not item.is_manual and values.keys() & change.bank_fields:
            raise BankDataError
        _check_amount(change.amount)
        if change.category_id is not None:
            category = self._get_category(change.category_id)
            is_scope_set = "scope" in values or "scope" in item.hand_set_fields
            if category.default_scope is not None and not is_scope_set:
                item.scope = category.default_scope
        if change.is_transfer is False or change.is_cash:
            self._separate(item)
        for name, value in values.items():
            setattr(item, name, value)
        if change.is_cash and not (item.is_transfer and item.account_id):
            raise ValidationError("Only a transfer of an account can be cash.")
        item.is_cash = item.is_cash and item.is_transfer
        item.hand_set_fields = sorted(
            {*item.hand_set_fields, *values} - change.bank_fields
        )
        return self._save(item, change)

    def add(self, new: NewTransaction) -> TransactionItem:
        """Add a manual entry.

        Raises:
            ValidationError: If the account or the category does not exist, the
                amount is zero, nothing tells the scope, or the VAT doesn't fit.
        """
        _check_amount(new.amount)
        scope = new.scope
        if new.category_id is not None:
            category = self._get_category(new.category_id)
            scope = scope or category.default_scope
        if new.account_id is not None:
            account = self.accounts.get_by_id(new.account_id)
            if account is None:
                raise ValidationError("The account does not exist.")
            scope = scope or account.scope
        if scope is None:
            raise ValidationError("Choose business or private.")
        item = Transaction(
            **new.model_dump(exclude={"scope"} | VAT_FIELDS), scope=scope
        )
        item.is_manual = True
        # The rest of the entry is its own data, like the data of a bank.
        chosen = new.model_fields_set & TransactionChange.model_fields.keys()
        item.hand_set_fields = sorted(
            chosen - TransactionChange.bank_fields - VAT_FIELDS
        )
        return self._save(item, new)

    def delete(self, transaction_id: UUID) -> None:
        """Delete a manual entry.

        Raises:
            TransactionNotFoundError: If the transaction does not exist.
            BankTransactionDeletionError: If it came from a bank. The next sync
                would bring it back.
        """
        item = self._get(transaction_id)
        if not item.is_manual:
            raise BankTransactionDeletionError
        self._separate(item)
        self.vat.release(item)
        self.transactions.delete(item)
        self.session.commit()

    def _save(self, item: Transaction, change: VatChange) -> TransactionItem:
        self.transactions.save(item)
        self.vat.update(item, change)
        self.session.commit()
        # So it has the VAT that it pays now.
        self.session.refresh(item)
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


def _check_amount(amount: int | None) -> None:
    if amount == 0:
        raise ValidationError("The amount can't be zero.")
