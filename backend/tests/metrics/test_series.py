from datetime import date

from factories import make_expense_category, make_income_category, make_transaction

from backend.models import CategoryType, IncomeSource
from backend.services.metrics.monthly import last_months
from backend.services.metrics.months import Month
from backend.services.metrics.series import (
    SpendingType,
    income_series,
    spending_series,
)

SALARY = make_income_category()
RENT = make_expense_category("Rent", type=CategoryType.FIXED)
FOOD = make_expense_category("Food")
MONTHS = last_months(12, Month(2026, 12, 10))

TRANSACTIONS = [
    # The month before the first one.
    make_transaction(9_00, SALARY, date(2026, 1, 9)),
    make_transaction(1_000_00, SALARY, date(2026, 1, 10)),
    make_transaction(5_00, day=date(2026, 1, 20)),
    make_transaction(-500_00, RENT, date(2027, 1, 9)),
    make_transaction(-30_00, FOOD, date(2026, 12, 10)),
    make_transaction(10_00, FOOD, date(2026, 12, 11)),
    make_transaction(-7_00, day=date(2026, 12, 12)),
    make_transaction(-99_00, is_tax_payment=True, day=date(2026, 12, 12)),
]


def test_income_series() -> None:
    series = income_series(TRANSACTIONS, MONTHS)

    empty = dict.fromkeys(IncomeSource, 0)
    assert list(series) == MONTHS
    assert series[MONTHS[0]] == empty | {
        IncomeSource.EMPLOYER: 1_000_00,
        IncomeSource.OTHER: 5_00,
    }
    assert all(series[month] == empty for month in MONTHS[1:])


def test_spending_series() -> None:
    series = spending_series(TRANSACTIONS, MONTHS)

    assert list(series) == MONTHS
    assert series[MONTHS[-1]] == {
        SpendingType.FIXED: 500_00,
        SpendingType.VARIABLE: 20_00,
        SpendingType.UNCATEGORISED: 7_00,
    }
    empty = dict.fromkeys(SpendingType, 0)
    assert all(series[month] == empty for month in MONTHS[:-1])


def test_series_without_data() -> None:
    assert len(income_series([], MONTHS)) == len(spending_series([], MONTHS)) == 12
