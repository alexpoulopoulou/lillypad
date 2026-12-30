from datetime import date
from uuid import uuid7

import pytest
from factories import make_snapshot

from backend.models import Account, Scope
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.balances import (
    AccountBalance,
    MonthEndBalance,
    balances_on,
    changes_this_month,
    month_end_balances,
    summarise_balances,
)
from backend.services.metrics.months import Month

ONE, TWO = uuid7(), uuid7()
SNAPSHOTS = [
    make_snapshot(ONE, date(2026, 1, 12), 300_00),
    make_snapshot(ONE, date(2026, 1, 10), 100_00),
    make_snapshot(TWO, date(2026, 1, 11), 50_00),
]


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2026, 1, 9), {}),
        (date(2026, 1, 10), {ONE: 100_00}),
        # No snapshot of the first account on this day.
        (date(2026, 1, 11), {ONE: 100_00, TWO: 50_00}),
        (date(2026, 2, 1), {ONE: 300_00, TWO: 50_00}),
    ],
)
def test_balance_is_the_latest_snapshot(day: date, expected: dict[object, int]) -> None:
    assert balances_on(SNAPSHOTS, day) == expected


def test_accounts_have_their_share_of_the_total() -> None:
    balances = summarise_balances(SNAPSHOTS, date(2026, 1, 11))

    assert balances.total == 150_00
    assert balances.accounts == [
        AccountBalance(ONE, 100_00, 100_00 / 150_00),
        AccountBalance(TWO, 50_00, 50_00 / 150_00),
    ]


@pytest.mark.parametrize("day", range(9, 14))
def test_total_is_the_sum_of_the_accounts(day: int) -> None:
    balances = summarise_balances(SNAPSHOTS, date(2026, 1, day))

    assert balances.total == sum(account.amount for account in balances.accounts)


@pytest.mark.parametrize("amount", [0, -10_00])
def test_no_share_without_a_total_above_zero(amount: int) -> None:
    snapshots = [make_snapshot(ONE, date(2026, 1, 1), amount)]

    balances = summarise_balances(snapshots, date(2026, 1, 1))

    assert balances.total == amount
    assert balances.accounts == [AccountBalance(ONE, amount, None)]


def test_month_end_balances() -> None:
    accounts = [
        Account(id=ONE, scope=Scope.PRIVATE),
        Account(id=TWO, scope=Scope.BUSINESS),
    ]
    snapshots = [
        make_snapshot(ONE, date(2026, 2, 5), 100_00),
        make_snapshot(ONE, date(2026, 2, 10), 200_00),
        make_snapshot(TWO, date(2026, 2, 20), 50_00),
        # Nothing in the month of March.
        make_snapshot(ONE, date(2026, 4, 15), 400_00),
        make_snapshot(ONE, date(2026, 4, 17), 900_00),
    ]
    months = [Month(2025, 12, 10).shift(number) for number in range(5)]

    points = month_end_balances(snapshots, accounts, months, date(2026, 4, 16))

    assert points == [
        MonthEndBalance(months[0], None),
        MonthEndBalance(months[1], ScopedAmount(private=100_00)),
        MonthEndBalance(months[2], ScopedAmount(business=50_00, private=200_00)),
        MonthEndBalance(months[3], ScopedAmount(business=50_00, private=200_00)),
        # Still running, so it is the balance of today.
        MonthEndBalance(months[4], ScopedAmount(business=50_00, private=400_00)),
    ]


def test_change_since_the_day_before_the_month_began() -> None:
    unchanged = uuid7()
    snapshots = [
        make_snapshot(ONE, date(2026, 1, 7), 100_00),
        make_snapshot(ONE, date(2026, 1, 10), 500_00),
        make_snapshot(ONE, date(2026, 1, 20), 70_00),
        make_snapshot(TWO, date(2026, 1, 10), 50_00),
        make_snapshot(unchanged, date(2025, 12, 1), 10_00),
    ]

    changes = changes_this_month(snapshots, date(2026, 1, 25), start_day=10)

    assert changes == {ONE: -30_00, TWO: None, unchanged: 0}
