from datetime import date

from factories import make_expense_category, make_income_category, make_transaction

from backend.services.metrics.cash_flow import (
    MonthlyCashFlow,
    WealthPoint,
    cash_flow,
    cumulative_wealth,
)
from backend.services.metrics.months import Month

SALARY = make_income_category()
FOOD = make_expense_category()
JANUARY, FEBRUARY, MARCH, APRIL = (Month(2026, number, 10) for number in range(1, 5))

TRANSACTIONS = [
    make_transaction(1_000_00, SALARY, date(2026, 1, 10)),
    make_transaction(-300_00, FOOD, date(2026, 2, 9)),
    make_transaction(-200_00, is_tax_payment=True, day=date(2026, 1, 20)),
    make_transaction(-50_00, is_transfer=True, day=date(2026, 1, 20)),
    # Nothing in February.
    make_transaction(-600_00, FOOD, date(2026, 3, 10)),
]


def test_tax_payments_count_and_empty_months_are_zero() -> None:
    flows = cash_flow(TRANSACTIONS, [JANUARY, FEBRUARY, MARCH])

    assert flows == [
        MonthlyCashFlow(JANUARY, 1_000_00, 500_00),
        MonthlyCashFlow(FEBRUARY, 0, 0),
        MonthlyCashFlow(MARCH, 0, 600_00),
    ]
    assert [flow.net for flow in flows] == [500_00, 0, -600_00]


def test_wealth_is_the_running_total() -> None:
    assert cumulative_wealth(TRANSACTIONS, APRIL) == [
        WealthPoint(JANUARY, 500_00, 500_00),
        WealthPoint(FEBRUARY, 0, 500_00),
        WealthPoint(MARCH, -600_00, -100_00),
        WealthPoint(APRIL, 0, -100_00),
    ]


def test_wealth_without_data() -> None:
    assert cumulative_wealth([], APRIL) == []
