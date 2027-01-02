from datetime import date
from uuid import uuid7

import pytest
from factories import (
    make_account,
    make_bank_transaction,
    make_expense_category,
    save,
)
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Account, Category, Scope, Transaction

URL = "/api/v1/transactions"
CASH = {"booking_date": "2026-01-15", "amount": -5_00, "scope": "private"}


@pytest.fixture
def account(session: Session) -> Account:
    account = make_account(scope=Scope.BUSINESS)
    save(session, account)
    return account


@pytest.fixture
def food(session: Session) -> Category:
    food = make_expense_category("Food")
    save(session, food)
    return food


def test_add(user: TestClient, session: Session, food: Category) -> None:
    new = CASH | {
        "description": " Lunch ",
        "counterparty": "Bakery",
        "category_id": str(food.id),
        "note": "With friends",
    }

    response = user.post(URL, json=new)

    assert response.status_code == 201
    body = response.json()
    assert body == new | {
        "id": body["id"],
        "description": "Lunch",
        "currency": "EUR",
        "account_id": None,
        "is_transfer": False,
        "is_cash": False,
        "is_tax_payment": False,
        "is_manual": True,
        "vat": None,
        "pays_vat_of": [],
    }
    assert user.get(URL).json()["items"] == [body]
    saved = session.scalars(select(Transaction)).one()
    assert saved.hand_set_fields == ["category_id", "note", "scope"]


def test_scope_comes_from_the_category_or_the_account(
    user: TestClient, session: Session, account: Account, food: Category
) -> None:
    new = {
        "booking_date": "2026-01-15",
        "amount": 1,
        "account_id": str(account.id),
        "category_id": str(food.id),
    }
    assert user.post(URL, json=new).json()["scope"] == "business"

    food.default_scope = Scope.PRIVATE
    save(session, food)
    assert user.post(URL, json=new).json()["scope"] == "private"


def test_change(user: TestClient, session: Session) -> None:
    created = user.post(URL, json=CASH).json()
    change = {
        "booking_date": "2026-01-16",
        "amount": -6_00,
        "description": "Dinner",
        "counterparty": "Tavern",
        "note": "Late",
    }

    body = user.patch(f"{URL}/{created['id']}", json=change).json()

    assert body == created | change
    saved = session.scalars(select(Transaction)).one()
    assert saved.hand_set_fields == ["note", "scope"]


def test_delete(user: TestClient) -> None:
    url = f"{URL}/{user.post(URL, json=CASH).json()['id']}"

    response = user.delete(url)

    assert (response.status_code, response.content) == (204, b"")
    assert user.get(URL).json() == {"items": [], "total": 0}
    assert user.delete(url).status_code == 404


def test_delete_one_side_of_a_transfer(
    user: TestClient, session: Session, account: Account
) -> None:
    manual = user.post(URL, json=CASH).json()
    other = make_bank_transaction(account, 5_00)
    other.is_transfer = True
    save(session, other)
    mine = session.scalars(select(Transaction).where(Transaction.is_manual)).one()
    mine.is_transfer = True
    mine.transfer_pair_id, other.transfer_pair_id = other.id, mine.id
    save(session, mine, other)

    assert user.delete(f"{URL}/{manual['id']}").status_code == 204

    session.refresh(other)
    assert other.is_transfer is False
    assert other.transfer_pair_id is None


def test_bank_transaction_can_not_be_deleted(
    user: TestClient, session: Session, account: Account
) -> None:
    item = make_bank_transaction(account, -1, day=date(2026, 1, 1))
    save(session, item)

    response = user.delete(f"{URL}/{item.id}")

    assert response.status_code == 409
    assert "came from a bank" in response.json()["detail"]
    assert user.get(URL).json()["total"] == 1


@pytest.mark.parametrize(
    "wrong",
    [
        {"amount": 0},
        {"amount": 1.5},
        {"amount": 10**20},
        {"booking_date": "0001-01-01"},
        {"scope": None},
        {"account_id": str(uuid7())},
        {"category_id": str(uuid7())},
        {"is_manual": False},
        {"bank_transaction_id": "1"},
    ],
)
def test_refused_entries(user: TestClient, wrong: dict[str, object]) -> None:
    assert user.post(URL, json=CASH | wrong).status_code == 422
    assert user.get(URL).json()["total"] == 0


@pytest.mark.parametrize("wrong", [{"amount": 0}, {"amount": None}])
def test_refused_changes_of_an_entry(
    user: TestClient, wrong: dict[str, object]
) -> None:
    created = user.post(URL, json=CASH).json()

    assert user.patch(f"{URL}/{created['id']}", json=wrong).status_code == 422
