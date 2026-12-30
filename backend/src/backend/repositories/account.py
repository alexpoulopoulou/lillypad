"""Queries on the accounts."""

from collections.abc import Sequence

from sqlalchemy import select

from backend.models import Account
from backend.repositories.base import BaseRepository


class AccountRepository(BaseRepository[Account]):
    """Repository of the accounts."""

    model = Account

    def list_all(self) -> Sequence[Account]:
        """Return every account by name."""
        statement = select(Account).order_by(Account.name, Account.id)
        return self.session.scalars(statement).all()

    def list_linked(self) -> Sequence[Account]:
        """Return the accounts that can be read from a bank, by name."""
        statement = (
            select(Account)
            .where(
                Account.bank_account_id.is_not(None),
                Account.bank_session_id.is_not(None),
            )
            .order_by(Account.name, Account.id)
        )
        return self.session.scalars(statement).all()
