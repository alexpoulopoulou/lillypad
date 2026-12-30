"""What changed: the categories that differ most from a usual month."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from backend.models import CategoryType, Transaction
from backend.services.metrics.expenses import spending_by_category
from backend.services.metrics.kinds import Kind, only
from backend.services.metrics.monthly import split_by_month
from backend.services.metrics.months import Month
from backend.services.metrics.usual import usual_spending

LARGEST_COUNT = 5


@dataclass(frozen=True)
class Change:
    """A category with its spending and its usual spending, in cents."""

    category_id: UUID
    name: str
    amount: int
    usual: int

    @property
    def difference(self) -> int:
        """Above zero if more than usual was spent."""
        return self.amount - self.usual


@dataclass(frozen=True)
class Comparison:
    """A month next to the usual one.

    Attributes:
        month_count: How many full months it is compared with. 0 without any.
        changes: The largest differences, largest first.
    """

    month_count: int
    changes: list[Change]


def find_changes(
    transactions: Sequence[Transaction], month: Month, today: date, month_count: int
) -> Comparison:
    """Return the five largest differences from a usual month, largest first.

    While the month is running, variable categories are compared with the same
    days of the earlier months. Fixed bills are compared with whole months, and
    are only listed when they are higher. So a bill that is paid on another day
    than usual is not a change.

    Uncategorised expenses are not listed. Without any earlier month, nothing
    is usual yet, so the list is empty.

    Args:
        transactions: Every transaction since tracking began.
        month: The month to look at.
        today: The date of today, which tells if the month is running.
        month_count: How many full months the usual spending looks back.
    """
    is_running = month.first_day <= today <= month.last_day
    whole = usual_spending(transactions, month, month_count)
    if whole.month_count == 0:
        return Comparison(0, [])
    same_days = (
        usual_spending(transactions, month, month_count, up_to=today)
        if is_running
        else whole
    )
    last_day = today if is_running else month.last_day
    amounts = spending_by_category(
        item
        for item in split_by_month(transactions, [month])[month]
        if item.booking_date <= last_day
    )
    categories = {
        item.category.id: item.category
        for item in only(Kind.EXPENSE, transactions)
        if item.category is not None
    }

    changes = []
    for category in categories.values():
        is_running_bill = is_running and category.type is CategoryType.FIXED
        usual = whole if is_running_bill else same_days
        change = Change(
            category.id,
            category.name,
            amounts.get(category.id, 0),
            usual.by_category.get(category.id, 0),
        )
        if change.difference > 0 or (change.difference < 0 and not is_running_bill):
            changes.append(change)
    changes.sort(key=lambda change: (-abs(change.difference), change.name))
    return Comparison(whole.month_count, changes[:LARGEST_COUNT])
