"""Expenses: money that went out, minus refunds."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from backend.models import Category, Scope, Transaction
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.kinds import Kind, only


@dataclass(frozen=True)
class Expense:
    """Something that counts as spent. The amount is below zero if it costs."""

    booking_date: date
    amount: int
    category: Category | None
    scope: Scope


def expenses_of(transactions: Iterable[Transaction]) -> list[Expense]:
    """Return what counts as spent, without tax payments.

    What was paid of the VAT of an invoice counts on the day of its income, and
    the payment itself doesn't. VAT that is not paid yet is only planned.
    """
    items = list(transactions)
    return [
        Expense(item.booking_date, item.amount, item.category, item.scope)
        for item in only(Kind.EXPENSE, items)
    ] + [
        Expense(
            item.booking_date,
            -item.vat.paid_amount,
            item.vat.category,
            item.vat.category.default_scope or item.scope,
        )
        for item in only(Kind.INCOME, items)
        if item.vat is not None and item.vat.paid_amount is not None
    ]


def spending(transactions: Iterable[Transaction]) -> ScopedAmount:
    """Return the expenses by scope, without tax payments.

    The tax provision covers the tax already. Savings, the budget table and the
    split by type use this total.
    """
    return _expenses(expenses_of(transactions))


def cash_expenses(transactions: Iterable[Transaction]) -> ScopedAmount:
    """Return the expenses by scope, with the payments of tax and VAT.

    This is the money that really went out, on the day it did. Cash flow and Runway use this total.
    """
    items = list(transactions)
    return _expenses(
        item
        for kind in (Kind.EXPENSE, Kind.TAX_PAYMENT, Kind.VAT_PAYMENT)
        for item in only(kind, items)
    )


def spending_by_category(transactions: Iterable[Transaction]) -> dict[UUID | None, int]:
    """Return the expenses of each category ID, without tax payments.

    Uncategorised expenses have the key `None`. A category can be below zero, if
    its refunds are higher than its expenses.
    """
    totals: defaultdict[UUID | None, int] = defaultdict(int)
    for item in expenses_of(transactions):
        totals[item.category.id if item.category else None] -= item.amount
    return dict(totals)


def _expenses(items: Iterable[Transaction | Expense]) -> ScopedAmount:
    # Refunds are above zero, so they lower the total.
    return ScopedAmount.sum((item.scope, -item.amount) for item in items)
