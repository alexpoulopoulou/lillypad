"""Queries on the links to a bank that were started."""

from datetime import datetime

from sqlalchemy import delete

from backend.models import BankLink
from backend.repositories.base import BaseRepository


class BankLinkRepository(BaseRepository[BankLink]):
    """Repository of the links to a bank that were started."""

    model = BankLink

    def take(self, state: str) -> datetime | None:
        """Delete the link with this state, and return when it expires.

        Two requests at the same time can't both get it.
        """
        statement = (
            delete(BankLink)
            .where(BankLink.state == state)
            .returning(BankLink.expires_at)
        )
        return self.session.scalar(statement)

    def delete_expired(self, now: datetime) -> None:
        """Delete the links that nobody finished in time."""
        self.session.execute(delete(BankLink).where(BankLink.expires_at <= now))
