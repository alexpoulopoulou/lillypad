"""Runway: how long the money would last without any income."""

from collections.abc import Sequence
from dataclasses import dataclass

from backend.models import Transaction
from backend.services.metrics.amounts import average
from backend.services.metrics.expenses import cash_expenses
from backend.services.metrics.monthly import split_by_month, tracked_months
from backend.services.metrics.months import Month


@dataclass(frozen=True)
class Runway:
    """How many months the total balance would last.

    Attributes:
        months: `None` without a balance, a full month or expenses.
        month_count: How many full months the average expenses are over.
        average_expenses: The average of a month. `None` without a full month.
    """

    months: float | None
    month_count: int
    average_expenses: int | None


def runway(
    total_balance: int | None,
    transactions: Sequence[Transaction],
    current: Month,
    month_count: int,
) -> Runway:
    """Divide the total balance by the average expenses of the last full months.

    Tax payments count as expenses here, because they take real money.

    Args:
        total_balance: The balance of all accounts together. `None` if no
            balance is known yet.
        transactions: Every transaction since tracking began.
        current: The month of today. It is not full yet, so it doesn't count.
        month_count: How many full months to look back. With a shorter history,
            the average is over the months there are.
    """
    months = tracked_months(transactions, current.previous())[-month_count:]
    split = split_by_month(transactions, months)
    expenses = sum(cash_expenses(items).total for items in split.values())
    usual = average(expenses, len(months)) if months else None
    if total_balance is None or expenses <= 0:
        return Runway(None, len(months), usual)
    # Without any money, it doesn't last at all.
    left = max(0, total_balance) * len(months) / expenses
    return Runway(left, len(months), usual)
