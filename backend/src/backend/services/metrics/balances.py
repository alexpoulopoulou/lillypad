"""Balances of the accounts."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from backend.models import BalanceSnapshot


@dataclass(frozen=True)
class AccountBalance:
    """The balance of one account.

    Attributes:
        amount: The balance in cents.
        share: The part of the total, where 1 is everything. `None` if the total
            is not above zero, because a share then has no meaning.
    """

    account_id: UUID
    amount: int
    share: float | None


@dataclass(frozen=True)
class Balances:
    """The balances on one day. The total is always the sum of the accounts."""

    total: int
    accounts: list[AccountBalance]


def balances_on(snapshots: Iterable[BalanceSnapshot], day: date) -> dict[UUID, int]:
    """Return the balance of each account ID on a day.

    It is the latest snapshot up to that day, so a day without a sync keeps the
    last known balance. An account without any snapshot by then is not there.
    """
    latest: dict[UUID, BalanceSnapshot] = {}
    for snapshot in snapshots:
        known = latest.get(snapshot.account_id)
        if snapshot.date <= day and (known is None or snapshot.date > known.date):
            latest[snapshot.account_id] = snapshot
    return {account_id: snapshot.amount for account_id, snapshot in latest.items()}


def summarise_balances(snapshots: Iterable[BalanceSnapshot], day: date) -> Balances:
    """Return the balance of every account on a day, its share and the total."""
    amounts = balances_on(snapshots, day)
    total = sum(amounts.values())
    return Balances(
        total,
        [
            AccountBalance(account_id, amount, amount / total if total > 0 else None)
            for account_id, amount in amounts.items()
        ],
    )
