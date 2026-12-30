"""Queries on the bank sessions."""

from backend.models import BankSession
from backend.repositories.base import BaseRepository


class BankSessionRepository(BaseRepository[BankSession]):
    """Repository of the bank sessions."""

    model = BankSession
