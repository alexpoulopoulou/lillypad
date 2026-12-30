"""Income and spending per month, for the charts of the Overview."""

from collections.abc import Iterable, Sequence
from enum import StrEnum

from backend.models import CategoryType, IncomeSource, Transaction
from backend.services.metrics.income import income_by_source
from backend.services.metrics.kinds import Kind, only
from backend.services.metrics.monthly import split_by_month
from backend.services.metrics.months import Month


class SpendingType(StrEnum):
    """The parts that spending is split into."""

    FIXED = "fixed"
    VARIABLE = "variable"
    UNCATEGORISED = "uncategorised"


def spending_type_of(transaction: Transaction) -> SpendingType:
    """Return the part that an expense belongs to."""
    if transaction.category is None:
        return SpendingType.UNCATEGORISED
    if transaction.category.type is CategoryType.FIXED:
        return SpendingType.FIXED
    return SpendingType.VARIABLE


def spending_by_type(transactions: Iterable[Transaction]) -> dict[SpendingType, int]:
    """Return the expenses of every type, without tax payments."""
    totals = dict.fromkeys(SpendingType, 0)
    for item in only(Kind.EXPENSE, transactions):
        totals[spending_type_of(item)] -= item.amount
    return totals


def income_series(
    transactions: Iterable[Transaction], months: Sequence[Month]
) -> dict[Month, dict[IncomeSource, int]]:
    """Return the income before tax of each month, by source."""
    return {
        month: income_by_source(items)
        for month, items in split_by_month(transactions, months).items()
    }


def spending_series(
    transactions: Iterable[Transaction], months: Sequence[Month]
) -> dict[Month, dict[SpendingType, int]]:
    """Return the spending of each month, by type."""
    return {
        month: spending_by_type(items)
        for month, items in split_by_month(transactions, months).items()
    }
