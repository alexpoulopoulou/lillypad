"""Cash flow: the money that really came in and went out, with tax payments."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import accumulate

from backend.models import Transaction
from backend.services.metrics.expenses import cash_expenses
from backend.services.metrics.income import income
from backend.services.metrics.monthly import split_by_month, tracked_months
from backend.services.metrics.months import Month


@dataclass(frozen=True)
class MonthlyCashFlow:
    """The cash flow of one month, in cents."""

    month: Month
    income: int
    expenses: int

    @property
    def net(self) -> int:
        """Income − expenses."""
        return self.income - self.expenses


@dataclass(frozen=True)
class WealthPoint:
    """The net cash flow of a month, and of every month up to it added up."""

    month: Month
    net: int
    total: int


def cash_flow(
    transactions: Iterable[Transaction], months: Sequence[Month]
) -> list[MonthlyCashFlow]:
    """Return the cash flow of each month. A month without data has zeros."""
    return [
        MonthlyCashFlow(month, income(items).total, cash_expenses(items).total)
        for month, items in split_by_month(transactions, months).items()
    ]


def cumulative_wealth(
    transactions: Sequence[Transaction], last: Month
) -> list[WealthPoint]:
    """Return the running total of the net cash flow.

    It starts from 0 before the first tracked month, so the first point is the
    net cash flow of that month.

    Args:
        transactions: Every transaction since tracking began.
        last: The last month to return.
    """
    flows = cash_flow(transactions, tracked_months(transactions, last))
    totals = accumulate(flow.net for flow in flows)
    return [
        WealthPoint(flow.month, flow.net, total)
        for flow, total in zip(flows, totals, strict=True)
    ]
