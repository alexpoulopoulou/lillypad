from datetime import date

from factories import make_expense_category, make_income_category, make_transaction

from backend.models import BudgetOverride, PastBudget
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

JANUARY, FEBRUARY = Month(2026, 1, 10), Month(2026, 2, 10)


def test_part_of_a_month_counts_in_full() -> None:
    period = Period(date(2026, 1, 15), date(2026, 1, 16))

    planned = planned_budgets([FOOD, RENT, SALARY], [], [], period.months(10))

    assert planned == {FOOD.id: 100_00, RENT.id: 500_00}


def test_every_month_that_the_period_touches_counts() -> None:
    period = Period(date(2026, 1, 15), date(2026, 3, 10))

    assert planned_budgets([FOOD], [], [], period.months(10)) == {FOOD.id: 300_00}


def test_override_replaces_the_budget_of_its_month_only() -> None:
    overrides = [
        BudgetOverride(category_id=FOOD.id, month=date(2026, 2, 1), amount=0),
        BudgetOverride(category_id=RENT.id, month=date(2026, 1, 1), amount=600_00),
        BudgetOverride(category_id=RENT.id, month=date(2025, 2, 1), amount=1),
    ]

    planned = planned_budgets([FOOD, RENT], overrides, [], [JANUARY, FEBRUARY])

    assert planned == {FOOD.id: 100_00, RENT.id: 1_100_00}


def test_earlier_months_keep_their_budget() -> None:
    months = [Month(2026, number, 10) for number in range(1, 7)]
    past = [
        PastBudget(category_id=FOOD.id, end_month=date(2026, 3, 1), amount=1_00),
        PastBudget(category_id=FOOD.id, end_month=date(2026, 5, 1), amount=10_00),
    ]
    # A single month still goes first.
    override = BudgetOverride(
        category_id=FOOD.id, month=date(2026, 2, 1), amount=1_000_00
    )

    def plan(*chosen: Month) -> int:
        return planned_budgets([FOOD, RENT], [override], past, chosen)[FOOD.id]

    assert [plan(month) for month in months] == [
        1_00,
        1_000_00,
        10_00,
        10_00,
        100_00,
        100_00,
    ]
    assert plan(*months) == 1_221_00
    # The other category never changed.
    assert planned_budgets([RENT], [], past, months) == {RENT.id: 3_000_00}


def test_table_compares_the_plan_with_the_spending() -> None:
    transactions = [
        make_transaction(-130_00, FOOD),
        make_transaction(10_00, FOOD),
        make_transaction(-7_00),
        make_transaction(1_000_00, SALARY),
        make_transaction(-50_00, is_tax_payment=True),
        make_transaction(-50_00, is_transfer=True),
    ]

    table = budget_table([RENT, SALARY, FOOD], [], [], [JANUARY], transactions)

    assert table.rows == [
        BudgetRow(100_00, 120_00, FOOD.id, "Food"),
        BudgetRow(500_00, 0, RENT.id, "Rent"),
        BudgetRow(0, 7_00, None, None),
    ]
    assert [row.remaining for row in table.rows] == [-20_00, 500_00, -7_00]
    assert table.total == BudgetLine(planned=600_00, actual=127_00)
    assert table.total.actual == spending(transactions).total
