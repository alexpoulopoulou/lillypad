from uuid import uuid7

import pytest
from factories import (
    make_account,
    make_bank_transaction,
    make_expense_category,
    save,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import Category, Scope, Transaction

URL = "/api/v1/transactions"


@pytest.fixture
def food() -> Category:
    return make_expense_category("Food")


@pytest.fixture
def item(session: Session, food: Category) -> Transaction:
    """Save a private transaction of a bank."""
    account = make_account()
    save(session, account, food)
    item = make_bank_transaction(account, -10_00)
    save(session, item)
    return item


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("scope", "business"),
        ("note", "For the office"),
        ("is_transfer", True),
        ("is_tax_payment", True),
    ],
)
def test_change_of_a_field(
    user: TestClient, session: Session, item: Transaction, field: str, value: object
) -> None:
    before = user.get(URL).json()["items"][0]

    response = user.patch(f"{URL}/{item.id}", json={field: value})

    assert response.status_code == 200
    assert response.json() == before | {field: value}
    assert user.get(URL).json()["items"] == [response.json()]
    session.refresh(item)
    assert item.hand_set_fields == [field]


def test_category_can_be_set_and_removed(
    user: TestClient, session: Session, item: Transaction, food: Category
) -> None:
    url = f"{URL}/{item.id}"

    body = user.patch(url, json={"category_id": str(food.id)}).json()
    assert (body["category_id"], body["scope"]) == (str(food.id), "private")
    assert user.patch(url, json={"category_id": None}).json()["category_id"] is None

    # A removed category is a choice too.
    session.refresh(item)
    assert item.hand_set_fields == ["category_id"]


def test_every_change_is_remembered(
    user: TestClient, session: Session, item: Transaction
) -> None:
    user.patch(f"{URL}/{item.id}", json={"scope": "private"})
    user.patch(f"{URL}/{item.id}", json={"note": "Hello", "is_transfer": False})

    session.refresh(item)
    assert item.hand_set_fields == ["is_transfer", "note", "scope"]


def test_category_sets_its_default_scope(
    user: TestClient, session: Session, item: Transaction, food: Category
) -> None:
    food.default_scope = Scope.BUSINESS
    save(session, food)
    url, category = f"{URL}/{item.id}", {"category_id": str(food.id)}

    assert user.patch(url, json=category).json()["scope"] == "business"
    session.refresh(item)
    assert item.hand_set_fields == ["category_id"]

    # A scope that was chosen by hand stays.
    both = category | {"scope": "private"}
    assert user.patch(url, json=both).json()["scope"] == "private"
    assert user.patch(url, json=category).json()["scope"] == "private"


@pytest.mark.parametrize("is_set_by_hand", [False, True])
def test_not_a_transfer_separates_the_pair(
    user: TestClient, session: Session, item: Transaction, is_set_by_hand: bool
) -> None:
    account = make_account("Two")
    save(session, account)
    other = make_bank_transaction(account, 10_00)
    item.is_transfer = other.is_transfer = True
    if is_set_by_hand:
        other.hand_set_fields = ["is_transfer"]
    save(session, item, other)
    item.transfer_pair_id, other.transfer_pair_id = other.id, item.id
    save(session, item, other)

    body = user.patch(f"{URL}/{item.id}", json={"is_transfer": False}).json()

    assert body["is_transfer"] is False
    session.refresh(item)
    session.refresh(other)
    assert item.transfer_pair_id is other.transfer_pair_id is None
    assert other.is_transfer is is_set_by_hand


@pytest.mark.parametrize(
    "change",
    [
        {"amount": -1},
        {"booking_date": "2026-01-01"},
        {"description": "Other"},
        {"counterparty": "Other"},
        {"account_id": None},
        {"is_manual": True},
        {"hand_set_fields": []},
        {"scope": None},
        {"is_transfer": None},
        {"note": "a\x00b"},
        {"note": "a" * 501},
        {"category_id": str(uuid7())},
        # Nothing is saved if one field is refused.
        {"note": "Hello", "amount": -1},
    ],
)
def test_refused_changes(
    user: TestClient, item: Transaction, change: dict[str, object]
) -> None:
    before = user.get(URL).json()

    assert user.patch(f"{URL}/{item.id}", json=change).status_code == 422

    assert user.get(URL).json() == before


def test_unknown_transaction(user: TestClient) -> None:
    response = user.patch(f"{URL}/{uuid7()}", json={})

    assert response.status_code == 404
    assert response.json()["detail"] == "Transaction not found."
