from datetime import date
from uuid import uuid7

import pytest
from factories import make_snapshot

from backend.services.metrics.balances import (
    AccountBalance,
    balances_on,
    summarise_balances,
)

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
