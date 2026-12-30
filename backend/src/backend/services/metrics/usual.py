"""Usual spending: the average of the months before."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from backend.models import Transaction
from backend.services.metrics.expenses import spending_by_category
from backend.services.metrics.monthly import split_by_month, tracked_months
from backend.services.metrics.months import Month


@dataclass(frozen=True)
class UsualSpending:
    """The average spending per month.

    Attributes:
        month_count: How many months the average is over. 0 without history.
        by_category: The average of each category ID, in cents. A category
            without spending in those months is not there.
    """

    month_count: int
    by_category: dict[UUID | None, int]


def usual_spending(
    transactions: Sequence[Transaction],
    month: Month,
    month_count: int,
    up_to: date | None = None,
) -> UsualSpending:
    """Return the average spending of the full months before a month.

    Args:
        transactions: Every transaction since tracking began.
        month: The month to compare with. It is not part of the average.
        month_count: How many months to look back. With a shorter history, the
            average is over the months there are.
        up_to: A day of the month, if it is still running. Then only the same
            days of the earlier months count: on 27 December, the 10th to the
            27th of each month.
    """
    months = tracked_months(transactions, month.previous())[-month_count:]
    totals: defaultdict[UUID | None, int] = defaultdict(int)
    for earlier, items in split_by_month(transactions, months).items():
        last_day = earlier.matching_day(up_to, month) if up_to else earlier.last_day
        counted = [item for item in items if item.booking_date <= last_day]
        for category_id, amount in spending_by_category(counted).items():
            totals[category_id] += amount
    return UsualSpending(
        len(months),
        {
            category_id: _divide(total, len(months))
            for category_id, total in totals.items()
        },
    )


def _divide(total: int, count: int) -> int:
    """Divide and round to the nearest cent. Half a cent is rounded up."""
    return (2 * total + count) // (2 * count)
