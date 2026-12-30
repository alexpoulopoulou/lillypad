"""Income: money in income categories, and uncategorised money that came in."""

from collections.abc import Iterable

from backend.models import IncomeSource, Transaction
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.kinds import Kind, only


def income(transactions: Iterable[Transaction]) -> ScopedAmount:
    """Return the income by scope, before tax."""
    return ScopedAmount.sum(
        (item.scope, item.amount) for item in only(Kind.INCOME, transactions)
    )


def income_by_source(transactions: Iterable[Transaction]) -> dict[IncomeSource, int]:
    """Return the income of every source, before tax.

    Uncategorised income belongs to the source "other".
    """
    totals = dict.fromkeys(IncomeSource, 0)
    for item in only(Kind.INCOME, transactions):
        source = item.category.income_source if item.category else None
        totals[source or IncomeSource.OTHER] += item.amount
    return totals
