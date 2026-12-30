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

from backend.models import Category, Scope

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
