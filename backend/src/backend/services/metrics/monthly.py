"""Splits transactions into months."""

from collections.abc import Iterable, Sequence

from backend.models import Transaction
from backend.services.metrics.months import Month


def last_months(count: int, last: Month) -> list[Month]:
    """Return this many months, oldest first. The last one is included."""
    return [last.shift(-back) for back in reversed(range(count))]


def months_of_year(month: Month) -> list[Month]:
    """Return the 12 months of the year that a month belongs to."""
    return [Month(month.year, number, month.start_day) for number in range(1, 13)]


def tracked_months(transactions: Iterable[Transaction], last: Month) -> list[Month]:
    """Return the months from the first transaction to the last month.

    Months between them are there too when they have no data. Without any
    transaction, the list is empty.
    """
    days = [item.booking_date for item in transactions]
    if not days:
        return []
    month = Month.containing(min(days), last.start_day)
    months = []
    while month <= last:
        months.append(month)
        month = month.next()
    return months


def split_by_month(
    transactions: Iterable[Transaction], months: Sequence[Month]
) -> dict[Month, list[Transaction]]:
    """Return the transactions of each of the months, in the same order.

    Months without data have an empty list. Transactions of other months are
    left out.
    """
    split: dict[Month, list[Transaction]] = {month: [] for month in months}
    if months:
        start_day = months[0].start_day
        for item in transactions:
            month = Month.containing(item.booking_date, start_day)
            if month in split:
                split[month].append(item)
    return split
