"""Queries on the balance snapshots."""

from backend.models import BalanceSnapshot
from backend.repositories.base import BaseRepository


class BalanceSnapshotRepository(BaseRepository[BalanceSnapshot]):
    """Repository of the balance snapshots."""

    model = BalanceSnapshot
