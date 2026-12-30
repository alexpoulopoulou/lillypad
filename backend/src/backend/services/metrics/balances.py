"""Balances of the accounts."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from backend.models import Account, BalanceSnapshot
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.months import Month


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


@dataclass(frozen=True)
class MonthEndBalance:
    """The balance of all accounts at the end of a month, by scope.

    Attributes:
        amount: `None` before the first snapshot, because the balance of that
            time is not known.
    """

    month: Month
    amount: ScopedAmount | None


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


def month_end_balances(
    snapshots: Sequence[BalanceSnapshot],
    accounts: Iterable[Account],
    months: Iterable[Month],
    today: date,
) -> list[MonthEndBalance]:
    """Return the balance at the end of each month.

    A month that is still running has the balance of today.

    Args:
        snapshots: The snapshots of the months, and the latest one of each
            account before them.
        accounts: Every account, for its scope.
        months: The months to return.
        today: The date of today.
    """
    scopes = {account.id: account.scope for account in accounts}
    points = []
    for month in months:
        amounts = balances_on(snapshots, min(month.last_day, today))
        amount = ScopedAmount.sum(
            (scopes[account_id], balance) for account_id, balance in amounts.items()
        )
        points.append(MonthEndBalance(month, amount if amounts else None))
    return points


def changes_this_month(
    snapshots: Sequence[BalanceSnapshot], today: date, start_day: int
) -> dict[UUID, int | None]:
    """Return how much each account changed since the day before the month began.

    Transfers count too, because they change the balance. An account without a
    balance before the month has `None`.
    """
    month = Month.containing(today, start_day)
    before = balances_on(snapshots, month.previous().last_day)
    return {
        account_id: amount - before[account_id] if account_id in before else None
        for account_id, amount in balances_on(snapshots, today).items()
    }
