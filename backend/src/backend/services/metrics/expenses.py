"""Expenses: money that went out, minus refunds."""

from collections import defaultdict
from collections.abc import Iterable
from uuid import UUID

from backend.models import Transaction
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.kinds import Kind, only


def spending(transactions: Iterable[Transaction]) -> ScopedAmount:
    """Return the expenses by scope, without tax payments.

    The tax provision covers the tax already. Savings, the budget table and the
    split by type use this total.
    """
    return _expenses(only(Kind.EXPENSE, transactions))


def cash_expenses(transactions: Iterable[Transaction]) -> ScopedAmount:
    """Return the expenses by scope, with tax payments.

    This is the money that really went out. Cash flow and Runway use this total.
    """
    items = list(transactions)
    return _expenses(only(Kind.EXPENSE, items) + only(Kind.TAX_PAYMENT, items))


def spending_by_category(transactions: Iterable[Transaction]) -> dict[UUID | None, int]:
    """Return the expenses of each category ID, without tax payments.

    Uncategorised expenses have the key `None`. A category can be below zero, if
    its refunds are higher than its expenses.
    """
    totals: defaultdict[UUID | None, int] = defaultdict(int)
    for item in only(Kind.EXPENSE, transactions):
        totals[item.category.id if item.category else None] -= item.amount
    return dict(totals)


def _expenses(transactions: list[Transaction]) -> ScopedAmount:
    # Refunds are above zero, so they lower the total.
    return ScopedAmount.sum((item.scope, -item.amount) for item in transactions)
