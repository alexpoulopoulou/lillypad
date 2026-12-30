from datetime import date

import pytest
from factories import (
    make_expense_category,
    make_income_category,
    make_snapshot,
    make_transaction,
    save,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import Account, Category, CategoryType, Scope

URL = "/api/v1/insights"
LAST_YEAR = {"from": "2025-12-31", "to": "2026-01-09"}


@pytest.fixture
def food() -> Category:
    return make_expense_category("Food")


@pytest.fixture
def data(session: Session, food: Category) -> None:
    """Save data for four months. Today is 20 March 2026."""
    save(
        session,
        make_transaction(50_00, day=date(2025, 12, 10)),
        make_transaction(1_000_00, make_income_category(), date(2026, 1, 10)),
        make_transaction(-300_00, food, date(2026, 2, 9)),
        make_transaction(-200_00, day=date(2026, 2, 10), is_tax_payment=True),
        make_transaction(-100_00, food, date(2026, 3, 10)),
    )


@pytest.mark.usefixtures("data")
def test_cash_flow_of_the_year(user: TestClient) -> None:
    flows = user.get(URL).json()["cash_flow"]

    assert [flow["month"]["number"] for flow in flows] == list(range(1, 13))
    assert {flow["month"]["year"] for flow in flows} == {2026}
    assert [(flow["income"], flow["expenses"], flow["net"]) for flow in flows] == [
        (1_000_00, 300_00, 700_00),
        (0, 200_00, -200_00),
        (0, 100_00, -100_00),
        *[(0, 0, 0)] * 9,
    ]


@pytest.mark.usefixtures("data")
def test_cash_flow_is_of_the_year_in_which_the_period_ends(user: TestClient) -> None:
    # 9 January still belongs to the month of December.
    flows = user.get(URL, params=LAST_YEAR).json()["cash_flow"]

    assert {flow["month"]["year"] for flow in flows} == {2025}
    assert [flow["net"] for flow in flows] == [*[0] * 11, 50_00]


@pytest.mark.usefixtures("data")
def test_wealth_does_not_depend_on_the_period(user: TestClient) -> None:
    wealth = user.get(URL).json()["wealth"]

    assert [
        (point["month"]["number"], point["net"], point["total"]) for point in wealth
    ] == [
        (12, 50_00, 50_00),
        (1, 700_00, 750_00),
        (2, -200_00, 550_00),
        (3, -100_00, 450_00),
    ]
    assert user.get(URL, params=LAST_YEAR).json()["wealth"] == wealth


def test_no_data(user: TestClient) -> None:
    body = user.get(URL).json()

    assert body["wealth"] == []
    assert len(body["cash_flow"]) == 12
    assert body["changes"]["month_count"] == 0
    assert body["changes"]["categories"] == []


@pytest.mark.parametrize(
    ("params", "is_one_month"), [({"period": "last_month"}, True), (LAST_YEAR, False)]
)
def test_period(user: TestClient, params: dict[str, str], is_one_month: bool) -> None:
    period = user.get(URL, params=params).json()["period"]

    assert period["is_one_month"] is is_one_month
    assert period == user.get("/api/v1/overview", params=params).json()["period"]


@pytest.mark.usefixtures("data")
def test_runway(user: TestClient, session: Session) -> None:
    account = Account(name="One", bank="Test Bank", scope=Scope.PRIVATE)
    save(session, account)
    save(session, make_snapshot(account.id, date(2026, 3, 19), 1_000_00))

    # 500 of expenses in the 3 full months.
    assert user.get(URL).json()["runway"] == {
        "months": 6.0,
        "month_count": 3,
        "average_expenses": 166_67,
        "total_balance": 1_000_00,
    }


def test_no_runway_without_data(user: TestClient) -> None:
    assert user.get(URL).json()["runway"] == {
        "months": None,
        "month_count": 0,
        "average_expenses": None,
        "total_balance": None,
    }


@pytest.mark.usefixtures("data")
def test_fixed_and_variable_spending(
    user: TestClient, session: Session, food: Category
) -> None:
    rent = make_expense_category("Rent", type=CategoryType.FIXED)
    save(
        session,
        make_transaction(-500_00, rent, date(2026, 3, 11)),
        make_transaction(-7_00, day=date(2026, 3, 11)),
    )

    assert user.get(URL).json()["spending"] == {
        "fixed": {
            "total": 500_00,
            "largest": [
                {"category_id": str(rent.id), "name": "Rent", "amount": 500_00}
            ],
        },
        "variable": {
            "total": 100_00,
            "largest": [
                {"category_id": str(food.id), "name": "Food", "amount": 100_00}
            ],
        },
        "uncategorised": {"total": 7_00, "largest": []},
    }


@pytest.mark.usefixtures("data")
@pytest.mark.parametrize(
    ("params", "month", "is_running", "month_count", "amount", "usual"),
    [
        # Nothing was spent from the 10th to the 20th of the earlier months.
        ({}, 3, True, 3, 100_00, 0),
        # 300 in two months, and nothing in February.
        ({"period": "last_month"}, 2, False, 2, 0, 150_00),
        # A month in the future has nothing to compare yet.
        ({"from": "2026-03-10", "to": "2026-08-01"}, 3, True, 3, 100_00, 0),
    ],
)
def test_what_changed(
    user: TestClient,
    food: Category,
    params: dict[str, str],
    month: int,
    is_running: bool,
    month_count: int,
    amount: int,
    usual: int,
) -> None:
    changes = user.get(URL, params=params).json()["changes"]

    assert changes["month"]["number"] == month
    assert changes["is_running"] is is_running
    assert changes["month_count"] == month_count
    assert changes["categories"] == [
        {
            "category_id": str(food.id),
            "name": "Food",
            "amount": amount,
            "usual": usual,
            "difference": amount - usual,
        }
    ]
