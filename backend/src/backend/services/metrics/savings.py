"""Savings: what is left of the income."""

from collections.abc import Iterable
from dataclasses import dataclass

from backend.models import AppSettings, Transaction
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.expenses import spending
from backend.services.metrics.income import income
from backend.services.metrics.tax import tax_provision


@dataclass(frozen=True)
class Savings:
    """The savings of a period, by scope.

    A scope can be below zero, for example private when business pays it with
    transfers. The total is still correct.

    Attributes:
        before_tax: Income − expenses, without tax payments.
        after_tax: The same, minus the tax provision.
    """

    before_tax: ScopedAmount
    after_tax: ScopedAmount


def savings(transactions: Iterable[Transaction], settings: AppSettings) -> Savings:
    """Return the savings of the transactions of a period."""
    items = list(transactions)
    before_tax = income(items) - spending(items)
    return Savings(before_tax, before_tax - tax_provision(items, settings))
