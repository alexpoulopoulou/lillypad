from datetime import date

from factories import make_expense_category, make_income_category

from backend.models import BudgetOverride
from backend.services.metrics.budget import planned_budgets
from backend.services.metrics.months import Month
from backend.services.metrics.periods import Period

FOOD = make_expense_category("Food", budget=100_00)
RENT = make_expense_category("Rent", budget=500_00)
SALARY = make_income_category()

JANUARY, FEBRUARY = Month(2026, 1, 10), Month(2026, 2, 10)


def test_part_of_a_month_counts_in_full() -> None:
    period = Period(date(2026, 1, 15), date(2026, 1, 16))

    planned = planned_budgets([FOOD, RENT, SALARY], [], period.months(10))

    assert planned == {FOOD.id: 100_00, RENT.id: 500_00}


def test_every_month_that_the_period_touches_counts() -> None:
    period = Period(date(2026, 1, 15), date(2026, 3, 10))

    assert planned_budgets([FOOD], [], period.months(10)) == {FOOD.id: 300_00}


def test_override_replaces_the_budget_of_its_month_only() -> None:
    overrides = [
        BudgetOverride(category_id=FOOD.id, month=date(2026, 2, 1), amount=0),
        BudgetOverride(category_id=RENT.id, month=date(2026, 1, 1), amount=600_00),
        BudgetOverride(category_id=RENT.id, month=date(2025, 2, 1), amount=1),
    ]

    planned = planned_budgets([FOOD, RENT], overrides, [JANUARY, FEBRUARY])

    assert planned == {FOOD.id: 100_00, RENT.id: 1_100_00}
