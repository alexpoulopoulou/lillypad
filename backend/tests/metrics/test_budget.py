from datetime import date

from factories import (
    make_budget,
    make_expense_category,
    make_income_category,
    make_transaction,
)

from backend.services.metrics.budget import (
    BudgetLine,
    BudgetRow,
    budget_table,
    planned_budgets,
)
from backend.services.metrics.expenses import spending
from backend.services.metrics.months import Month
from backend.services.metrics.periods import Period

FOOD = make_expense_category("Food", budget=100_00)
RENT = make_expense_category("Rent", budget=500_00)
SALARY = make_income_category()

JANUARY = Month(2026, 1, 10)


def test_part_of_a_month_counts_in_full() -> None:
    period = Period(date(2026, 1, 15), date(2026, 1, 16))

    planned = planned_budgets([FOOD, RENT, SALARY], period.months(10))

    assert planned == {FOOD.id: 100_00, RENT.id: 500_00}


def test_every_month_that_the_period_touches_counts() -> None:
    period = Period(date(2026, 1, 15), date(2026, 3, 10))

    assert planned_budgets([FOOD], period.months(10)) == {FOOD.id: 300_00}


def test_budget_counts_until_the_next_one() -> None:
    months = [Month(2026, number, 10) for number in range(1, 7)]
    trips = make_expense_category("Trips")
    # The order in the list doesn't matter.
    trips.budgets = [
        make_budget(30_00, date(2026, 5, 1)),
        make_budget(10_00, date(2026, 2, 1)),
        make_budget(0, date(2026, 3, 1)),
    ]

    # January is before the first budget, so it has that one.
    assert [planned_budgets([trips, FOOD], [month])[trips.id] for month in months] == [
        10_00,
        10_00,
        0,
        0,
        30_00,
        30_00,
    ]
    assert planned_budgets([trips, FOOD], months) == {
        trips.id: 80_00,
        FOOD.id: 600_00,
    }


def test_table_compares_the_plan_with_the_spending() -> None:
    transactions = [
        make_transaction(-130_00, FOOD),
        make_transaction(10_00, FOOD),
        make_transaction(-7_00),
        make_transaction(1_000_00, SALARY),
        make_transaction(-50_00, is_tax_payment=True),
        make_transaction(-50_00, is_transfer=True),
    ]

    table = budget_table([RENT, SALARY, FOOD], [JANUARY], transactions)

    assert table.rows == [
        BudgetRow(100_00, 120_00, FOOD.id, "Food", None),
        BudgetRow(500_00, 0, RENT.id, "Rent", None),
        BudgetRow(0, 7_00, None, None, None),
    ]
    assert [row.remaining for row in table.rows] == [-20_00, 500_00, -7_00]
    assert table.total == BudgetLine(planned=600_00, actual=127_00)
    assert table.total.actual == spending(transactions).total
