"""Queries on the transactions."""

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
