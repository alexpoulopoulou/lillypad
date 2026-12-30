from uuid import uuid7

import pytest
from factories import make_expense_category, make_income_category, save
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import Category

URL = "/api/v1/budget-overrides"


@pytest.fixture
def food(session: Session) -> Category:
    food = make_expense_category("Food", budget=100_00)
    save(session, food)
    return food


def planned(client: TestClient) -> int:
    """Give the plan of the current month, which is March 2026."""
    amount = client.get("/api/v1/overview").json()["budget"]["total"]["planned"]
    assert isinstance(amount, int)
    return amount


def test_set_change_and_remove(user: TestClient, food: Category) -> None:
    category_id = str(food.id)
    url = f"{URL}/{category_id}/2026/3"

    response = user.put(url, json={"amount": 50_00})

    march = {"category_id": category_id, "year": 2026, "month": 3, "amount": 50_00}
    assert (response.status_code, response.json()) == (200, march)
    assert planned(user) == 50_00

    user.put(url, json={"amount": 0})
    january = user.put(f"{URL}/{category_id}/2026/1", json={"amount": 1}).json()
    assert user.get(URL).json() == [january, march | {"amount": 0}]
    assert planned(user) == 0

    assert user.delete(url).status_code == 204
    assert user.get(URL).json() == [january]
    assert planned(user) == 100_00
    assert user.delete(url).status_code == 404


@pytest.mark.parametrize("amount", [-1, None, 1.5, 10**20])
def test_wrong_amount(user: TestClient, food: Category, amount: object) -> None:
    response = user.put(f"{URL}/{food.id}/2026/3", json={"amount": amount})

    assert response.status_code == 422


@pytest.mark.parametrize("month", ["2026/0", "2026/13", "1999/1", "2100/1"])
def test_wrong_month(user: TestClient, food: Category, month: str) -> None:
    url = f"{URL}/{food.id}/{month}"

    assert user.put(url, json={"amount": 1}).status_code == 422


def test_category_must_be_an_expense(user: TestClient, session: Session) -> None:
    salary = make_income_category()
    save(session, salary)

    for category_id, status in ((salary.id, 422), (uuid7(), 404)):
        url = f"{URL}/{category_id}/2026/3"
        assert user.put(url, json={"amount": 1}).status_code == status
