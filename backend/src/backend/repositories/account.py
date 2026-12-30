"""Queries on the accounts."""

from backend.models import Account
from backend.repositories.base import BaseRepository


class AccountRepository(BaseRepository[Account]):
    """Repository of the accounts."""

    model = Account
