from datetime import date
from uuid import uuid7

import pytest
from factories import (
    make_account,
    make_bank_transaction,
    make_expense_category,
    make_transaction,
    save,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import Account, Category, Scope

URL = "/api/v1/transactions"


@pytest.fixture
def account() -> Account:
    return make_account(scope=Scope.BUSINESS)


@pytest.fixture
def food() -> Category:
    return make_expense_category("Food")


@pytest.fixture(autouse=True)
def data(session: Session, account: Account, food: Category) -> None:
    """Save five transactions. Their amounts tell them apart."""
    save(session, account)
    save(
        session,
        make_bank_transaction(account, -2, food, date(2026, 1, 2)),
        make_transaction(-1, food, date(2026, 1, 1)),
        make_transaction(-3, day=date(2026, 1, 3)),
        make_transaction(-4, day=date(2026, 1, 4), is_transfer=True),
        make_transaction(-5, day=date(2026, 1, 5), is_tax_payment=True),
    )


def amounts(client: TestClient, **params: str | int) -> list[int]:
    response = client.get(URL, params=params)
    assert response.status_code == 200, response.text
    return [item["amount"] for item in response.json()["items"]]


def test_newest_first(user: TestClient) -> None:
    assert amounts(user) == [-5, -4, -3, -2, -1]


def test_item(user: TestClient, account: Account, food: Category) -> None:
    item = user.get(URL, params={"account_id": str(account.id)}).json()["items"][0]

    assert item.pop("id")
    assert item == {
        "booking_date": "2026-01-02",
        "amount": -2,
        "currency": "EUR",
        "description": "",
        "counterparty": None,
        "account_id": str(account.id),
        "category_id": str(food.id),
        "scope": "business",
        "note": None,
        "is_transfer": False,
        "is_cash": False,
        "is_tax_payment": False,
        "is_manual": False,
        "vat": None,
        "pays_vat_of": [],
    }


def test_filters(user: TestClient, account: Account, food: Category) -> None:
    assert amounts(user, **{"from": "2026-01-04"}) == [-5, -4]
    assert amounts(user, to="2026-01-02") == [-2, -1]
    assert amounts(user, **{"from": "2026-01-02", "to": "2026-01-03"}) == [-3, -2]
    assert amounts(user, account_id=str(account.id)) == [-2]
    assert amounts(user, category_id=str(food.id)) == [-2, -1]
    assert amounts(user, scope="business") == [-2]
    # Transfers and tax payments don't need a category.
    assert amounts(user, uncategorised="true") == [-3]
    # Filters work together.
    assert amounts(user, category_id=str(food.id), scope="private") == [-1]
    assert amounts(user, category_id=str(uuid7())) == []


def test_pages(user: TestClient) -> None:
    assert amounts(user, limit=2) == [-5, -4]
    assert amounts(user, limit=2, offset=4) == [-1]
    assert amounts(user, offset=5) == []
    page = user.get(URL, params={"limit": 1, "to": "2026-01-02"}).json()
    assert (len(page["items"]), page["total"]) == (1, 2)


@pytest.mark.parametrize(
    "query",
    [
        "from=2026-01-02&to=2026-01-01",
        f"uncategorised=true&category_id={uuid7()}",
        "limit=0",
        "limit=201",
        "offset=-1",
        "scope=shared",
        "account_id=1",
    ],
)
def test_wrong_filter_is_refused(user: TestClient, query: str) -> None:
    assert user.get(f"{URL}?{query}").status_code == 422
