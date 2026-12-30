"""The response of the Balances screen."""

from uuid import UUID

from backend.models.account import Scope
from backend.models.schemas import AmountByScope, MonthInfo, Schema


class AccountCard(Schema):
    """An account with its latest balance.

    Attributes:
        balance: `None` before the first sync.
        share: The part of the total, where 1 is everything. `None` without a
            balance, or if the total is not above zero.
        change: The difference since the day before the month began. `None` if
            the balance of that day is not known.
    """

    account_id: UUID
    name: str
    bank: str
    scope: Scope
    balance: int | None
    share: float | None
    change: int | None


class BalanceMonth(Schema):
    """The balance at the end of a month. `None` before the first sync."""

    month: MonthInfo
    amount: AmountByScope | None


class BalancesOverview(Schema):
    """What Balances shows. The total is always the sum of the accounts.

    Attributes:
        history: The last 12 months. The running one has the balance of today.
    """

    total: int
    accounts: list[AccountCard]
    history: list[BalanceMonth]
