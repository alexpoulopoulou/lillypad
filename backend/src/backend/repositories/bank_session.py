"""Queries on the bank sessions."""

from sqlalchemy import select, update

from backend.models import Account, BankSession, BankSessionStatus
from backend.repositories.base import BaseRepository


class BankSessionRepository(BaseRepository[BankSession]):
    """Repository of the bank sessions."""

    model = BankSession

    def close_unused(self) -> None:
        """Close the consents that no account uses any more."""
        used = select(Account.bank_session_id).where(
            Account.bank_session_id.is_not(None)
        )
        self.session.execute(
            update(BankSession)
            .where(BankSession.id.not_in(used))
            .values(status=BankSessionStatus.CLOSED)
        )
