"""The response of the Balances screen."""

from uuid import UUID

from backend.models.account import Scope
from backend.models.schemas import Schema


class AccountCard(Schema):
    """An account with its latest balance.

    Attributes:
        balance: `None` before the first sync.
        share: The part of the total, where 1 is everything. `None` without a
            balance, or if the total is not above zero.
    """

    account_id: UUID
    name: str
    bank: str
    scope: Scope
    balance: int | None
    share: float | None


class BalancesOverview(Schema):
    """What Balances shows. The total is always the sum of the accounts."""

    total: int
    accounts: list[AccountCard]
