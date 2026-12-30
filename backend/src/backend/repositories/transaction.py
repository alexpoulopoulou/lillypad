"""Queries on the transactions."""

from collections.abc import Sequence
from datetime import date

from sqlalchemy import ColumnElement, select
from sqlalchemy.orm import joinedload

from backend.models import Account, Transaction
from backend.repositories.base import BaseRepository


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

    def _list(self, condition: ColumnElement[bool]) -> Sequence[Transaction]:
        statement = (
            select(Transaction)
            .where(condition)
            .order_by(Transaction.booking_date, Transaction.id)
            .options(joinedload(Transaction.category))
        )
        return self.session.scalars(statement).all()
