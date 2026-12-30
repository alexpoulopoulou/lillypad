from datetime import date

import pytest
from factories import make_expense_category, make_income_category, make_transaction

from backend.services.metrics.months import Month
from backend.services.metrics.runway import Runway, runway

FOOD = make_expense_category()
SALARY = make_income_category()
DECEMBER = Month(2026, 12, 10)

TRANSACTIONS = [
    make_transaction(-900_00, FOOD, date(2026, 9, 9)),
    make_transaction(-100_00, FOOD, date(2026, 9, 10)),
    make_transaction(-300_00, FOOD, date(2026, 10, 10)),
    make_transaction(20_00, FOOD, date(2026, 10, 11)),
    make_transaction(-220_00, is_tax_payment=True, day=date(2026, 12, 9)),
    make_transaction(5_000_00, SALARY, date(2026, 11, 10)),
    # The running month doesn't count.
    make_transaction(-999_00, FOOD, date(2026, 12, 10)),
]


def test_balance_divided_by_the_average_expenses() -> None:
    # 600 in 3 months, with the tax payment and the refund.
    assert runway(1_000_00, TRANSACTIONS, DECEMBER, 3) == Runway(5.0, 3, 200_00)


def test_short_history_uses_the_months_there_are() -> None:
    # 1,500 in 4 months.
    result = runway(1_500_00, TRANSACTIONS, DECEMBER, 6)

    assert result == Runway(4.0, 4, 375_00)


def test_month_without_expenses_lowers_the_average() -> None:
    transactions = [make_transaction(-100_00, FOOD, date(2026, 10, 10))]

    assert runway(100_00, transactions, DECEMBER, 6) == Runway(2.0, 2, 50_00)


def test_no_full_month() -> None:
    transactions = [make_transaction(-100_00, FOOD, date(2026, 12, 10))]

    assert runway(1_000_00, transactions, DECEMBER, 6) == Runway(None, 0, None)
    assert runway(1_000_00, [], DECEMBER, 6) == Runway(None, 0, None)


def test_no_expenses() -> None:
    transactions = [make_transaction(100_00, SALARY, date(2026, 11, 10))]

    assert runway(1_000_00, transactions, DECEMBER, 6) == Runway(None, 1, 0)


@pytest.mark.parametrize("balance", [0, -50_00])
def test_no_money(balance: int) -> None:
    assert runway(balance, TRANSACTIONS, DECEMBER, 3) == Runway(0, 3, 200_00)


def test_unknown_balance() -> None:
    assert runway(None, TRANSACTIONS, DECEMBER, 3) == Runway(None, 3, 200_00)
