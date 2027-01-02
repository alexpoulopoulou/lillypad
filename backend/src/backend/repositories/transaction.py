"""Queries on the transactions."""

from collections.abc import Collection, Sequence
from datetime import date
from uuid import UUID

from sqlalchemy import ColumnElement, func, or_, select, update
from sqlalchemy.orm import joinedload

from backend.models import Account, Category, InvoiceVat, Scope, Transaction
from backend.models.transaction_schemas import ExportFilter, TransactionFilter
from backend.repositories.base import BaseRepository

# Transfers and tax payments don't need a category.
NEEDS_CATEGORY = (
    Transaction.category_id.is_(None),
    Transaction.is_transfer.is_(False),
    Transaction.is_tax_payment.is_(False),
)


class TransactionRepository(BaseRepository[Transaction]):
    """Repository of the transactions."""

    model = Transaction

    def add(self, entity: Transaction) -> None:
        """Add a transaction. Without a scope, it gets the one of its account."""
        if entity.scope is None and entity.account_id is not None:
            account = self.session.get(Account, entity.account_id)
            if account is not None:
                entity.scope = account.scope
        super().add(entity)

    def list_between(self, first_day: date, last_day: date) -> Sequence[Transaction]:
        """Return the transactions of a period with their categories, oldest first."""
        return self._list(Transaction.booking_date.between(first_day, last_day))

    def list_until(self, day: date) -> Sequence[Transaction]:
        """Return every transaction up to a day, like `list_between`."""
        return self._list(Transaction.booking_date <= day)

    def list_matches(self, filters: ExportFilter) -> Sequence[Transaction]:
        """Return every match, like `list_between`."""
        return self._list(*_get_conditions(filters))

    def _list(self, *conditions: ColumnElement[bool]) -> Sequence[Transaction]:
        statement = (
            select(Transaction)
            .where(*conditions)
            .order_by(Transaction.booking_date, Transaction.id)
            .options(joinedload(Transaction.category))
        )
        return self.session.scalars(statement).all()

    def search(self, filters: TransactionFilter) -> tuple[Sequence[Transaction], int]:
        """Return one page of the matches, newest first, and how many there are."""
        conditions = _get_conditions(filters)
        if filters.account_id is not None:
            conditions.append(Transaction.account_id == filters.account_id)
        if filters.category_id is not None:
            # The VAT of an invoice counts in a category of its own.
            with_vat = select(InvoiceVat.transaction_id).where(
                InvoiceVat.category_id == filters.category_id
            )
            conditions.append(
                or_(
                    Transaction.category_id == filters.category_id,
                    Transaction.id.in_(with_vat),
                )
            )
        if filters.uncategorised:
            conditions += NEEDS_CATEGORY
        statement = (
            select(Transaction)
            .where(*conditions)
            .order_by(Transaction.booking_date.desc(), Transaction.id.desc())
        )
        count = select(func.count()).select_from(Transaction).where(*conditions)
        page = self._page(statement, filters.offset, filters.limit)
        return page, self.session.scalar(count) or 0

    def remove_category(self, category_id: UUID) -> None:
        """Make the transactions of a category uncategorised.

        The category doesn't count as set by hand any more, so a rule can give
        them another one.
        """
        self.session.execute(
            update(Transaction)
            .where(Transaction.category_id == category_id)
            .values(
                category_id=None,
                hand_set_fields=func.array_remove(
                    Transaction.hand_set_fields, "category_id"
                ),
            )
        )

    def list_uncategorised(self) -> Sequence[Transaction]:
        """Return every transaction that still needs a category."""
        return self.session.scalars(select(Transaction).where(*NEEDS_CATEGORY)).all()

    def list_unpaired(self) -> Sequence[Transaction]:
        """Return the transactions of an account that are in no transfer pair."""
        statement = select(Transaction).where(
            Transaction.account_id.is_not(None), Transaction.transfer_pair_id.is_(None)
        )
        return self.session.scalars(statement).all()

    def change_account_scope(self, account_id: UUID, scope: Scope) -> None:
        """Give a scope to the transactions that have the one of their account.

        A scope that was set by hand stays, and so does one from a category.
        """
        without_scope = select(Category.id).where(Category.default_scope.is_(None))
        self.session.execute(
            update(Transaction)
            .where(
                Transaction.account_id == account_id,
                func.array_position(Transaction.hand_set_fields, "scope").is_(None),
                or_(
                    Transaction.category_id.is_(None),
                    Transaction.category_id.in_(without_scope),
                ),
            )
            .values(scope=scope)
        )

    def get_by_bank_ids(
        self, account_id: UUID, bank_ids: Collection[str]
    ) -> dict[str, Transaction]:
        """Return the transactions of an account with these IDs, by ID."""
        statement = select(Transaction).where(
            Transaction.account_id == account_id,
            Transaction.bank_transaction_id.in_(bank_ids),
        )
        return {
            item.bank_transaction_id: item
            for item in self.session.scalars(statement)
            if item.bank_transaction_id is not None
        }


def _get_conditions(filters: ExportFilter) -> list[ColumnElement[bool]]:
    """Return the conditions of the period and the scope."""
    conditions: list[ColumnElement[bool]] = []
    if filters.first_day is not None:
        conditions.append(Transaction.booking_date >= filters.first_day)
    if filters.last_day is not None:
        conditions.append(Transaction.booking_date <= filters.last_day)
    if filters.scope is not None:
        conditions.append(Transaction.scope == filters.scope)
    return conditions
