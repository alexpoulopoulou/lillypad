from datetime import date

import pytest
from factories import (
    make_expense_category,
    make_income_category,
    make_transaction,
    save,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import BudgetOverride, Category, CategoryType, Scope

URL = "/api/v1/overview"
# Today is 20 March 2026, so the current month is 10 March to 9 April.
IN_MARCH, IN_FEBRUARY = date(2026, 3, 10), date(2026, 3, 9)


@pytest.fixture
def food() -> Category:
    return make_expense_category("Food", budget=300_00)


@pytest.fixture(autouse=True)
def data(session: Session, food: Category) -> None:
    salary = make_income_category()
    save(
        session,
        make_transaction(1_000_00, salary, IN_MARCH, Scope.BUSINESS),
        make_transaction(-100_00, food, IN_MARCH),
        make_transaction(-7_00, day=IN_MARCH),
        make_transaction(-50_00, day=IN_MARCH, is_tax_payment=True),
        make_transaction(-400_00, food, IN_FEBRUARY),
    )


def test_cards_of_the_current_month(user: TestClient) -> None:
    body = user.get(URL).json()

    assert body["period"] == {
        "first_day": "2026-03-10",
        "last_day": "2026-04-09",
        "is_one_month": True,
    }
    # The tax provision is 30.8% of the salary.
    assert body["savings"] == {
        "total": 585_00,
        "business": 692_00,
        "private": -107_00,
    }
    assert body["savings_before_tax"] == {
        "total": 893_00,
        "business": 1_000_00,
        "private": -107_00,
    }
    assert body["expenses"] == {"total": 107_00, "business": 0, "private": 107_00}


def test_cards_of_other_days(user: TestClient) -> None:
    body = user.get(URL, params={"from": "2026-03-09", "to": "2026-03-10"}).json()

    assert body["period"]["is_one_month"] is False
    assert body["expenses"]["total"] == 507_00


def test_budget_table(user: TestClient, session: Session, food: Category) -> None:
    unused = make_expense_category("Unused", budget=20_00)
    refunded = make_expense_category("Refunded", budget=0)
    save(
        session,
        unused,
        make_transaction(-5_00, refunded, IN_MARCH),
        make_transaction(5_00, refunded, IN_MARCH),
        BudgetOverride(category_id=food.id, month=date(2026, 3, 1), amount=80_00),
        BudgetOverride(category_id=food.id, month=date(2026, 4, 1), amount=1),
    )

    body = user.get(URL).json()

    def row(
        category: Category | None, planned: int, actual: int, has_spending: bool
    ) -> dict[str, object]:
        return {
            "category_id": str(category.id) if category else None,
            "name": category.name if category else None,
            "planned": planned,
            "actual": actual,
            "remaining": planned - actual,
            "has_spending": has_spending,
        }

    assert body["budget"] == {
        "categories": [
            row(food, 80_00, 100_00, True),
            row(refunded, 0, 0, True),
            row(unused, 20_00, 0, False),
            row(None, 0, 7_00, True),
        ],
        "total": {"planned": 100_00, "actual": 107_00, "remaining": -7_00},
    }
    assert body["budget"]["total"]["actual"] == body["expenses"]["total"]


def test_budget_counts_every_month_of_the_period(user: TestClient) -> None:
    body = user.get(URL, params={"from": "2026-03-09", "to": "2026-03-10"}).json()

    assert body["budget"]["total"]["planned"] == 600_00


def test_charts_cover_the_last_12_months(user: TestClient, session: Session) -> None:
    rent = make_expense_category("Rent", type=CategoryType.FIXED)
    save(
        session,
        make_transaction(-500_00, rent, date(2025, 4, 10)),
        make_transaction(-900_00, rent, date(2025, 4, 9)),
        make_transaction(3_00, day=date(2025, 4, 10)),
    )

    body = user.get(URL).json()

    income, expenses = body["income_by_month"], body["expenses_by_month"]
    assert len(income) == len(expenses) == 12
    april = {
        "year": 2025,
        "number": 4,
        "first_day": "2025-04-10",
        "last_day": "2025-05-09",
    }
    assert income[0] == {"month": april, "employer": 0, "freelance": 0, "other": 3_00}
    assert expenses[0] == {
        "month": april,
        "fixed": 500_00,
        "variable": 0,
        "uncategorised": 0,
    }
    assert income[-1]["month"]["number"] == 3
    assert income[-1]["employer"] == 1_000_00
    assert (expenses[-1]["variable"], expenses[-1]["uncategorised"]) == (100_00, 7_00)


def test_charts_do_not_depend_on_the_period(user: TestClient) -> None:
    current = user.get(URL).json()
    other = user.get(URL, params={"from": "2020-01-01", "to": "2020-01-02"}).json()

    assert other["expenses"] != current["expenses"]
    for chart in ("income_by_month", "expenses_by_month"):
        assert other[chart] == current[chart]
