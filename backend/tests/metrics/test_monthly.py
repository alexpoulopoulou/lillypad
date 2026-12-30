from datetime import date

from factories import make_transaction

from backend.services.metrics.monthly import (
    last_months,
    split_by_month,
    tracked_months,
)
from backend.services.metrics.months import Month

NOVEMBER, DECEMBER, JANUARY = (
    Month(2026, 11, 10),
    Month(2026, 12, 10),
    Month(2027, 1, 10),
)


def test_last_months() -> None:
    assert last_months(3, JANUARY) == [NOVEMBER, DECEMBER, JANUARY]


def test_tracked_months_start_with_the_first_transaction() -> None:
    transactions = [
        make_transaction(1, day=date(2027, 1, 20)),
        make_transaction(1, day=date(2026, 12, 9)),
    ]

    assert tracked_months(transactions, JANUARY) == [NOVEMBER, DECEMBER, JANUARY]
    assert tracked_months([], JANUARY) == []


def test_split_by_month() -> None:
    first = make_transaction(1, day=date(2026, 12, 9))
    last = make_transaction(1, day=date(2027, 1, 10))
    too_early = make_transaction(1, day=date(2026, 11, 9))

    split = split_by_month([last, too_early, first], [NOVEMBER, DECEMBER, JANUARY])

    assert split == {NOVEMBER: [first], DECEMBER: [], JANUARY: [last]}
    assert split_by_month([first], []) == {}
