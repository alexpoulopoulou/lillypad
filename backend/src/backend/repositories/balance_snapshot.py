"""Queries on the balance snapshots."""

from collections.abc import Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on

from backend.models import BalanceSnapshot
from backend.repositories.base import BaseRepository


class BalanceSnapshotRepository(BaseRepository[BalanceSnapshot]):
    """Repository of the balance snapshots."""

    model = BalanceSnapshot

    def list_latest(self, day: date) -> Sequence[BalanceSnapshot]:
        """Return the latest snapshot of each account up to a day."""
        statement = (
            select(BalanceSnapshot)
            .where(BalanceSnapshot.date <= day)
            .ext(distinct_on(BalanceSnapshot.account_id))
            .order_by(BalanceSnapshot.account_id, BalanceSnapshot.date.desc())
        )
        return self.session.scalars(statement).all()

    def list_since(self, day: date) -> Sequence[BalanceSnapshot]:
        """Return the snapshots after a day, and the latest one up to it.

        So the balance of every account is known on each day from this one.
        """
        statement = select(BalanceSnapshot).where(BalanceSnapshot.date > day)
        return [*self.list_latest(day), *self.session.scalars(statement)]
