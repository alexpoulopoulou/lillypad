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

from backend.models import Account, Category, Transaction

URL = "/api/v1/rules"


@pytest.fixture
def account(session: Session) -> Account:
    account = make_account()
    save(session, account)
    return account


@pytest.fixture
def food(session: Session) -> Category:
    food = make_expense_category("Food")
    save(session, food)
    return food


def add(
    session: Session,
    account: Account,
    description: str,
    category: Category | None = None,
    counterparty: str | None = None,
) -> Transaction:
    item = make_bank_transaction(account, -1_00, category)
    item.description, item.counterparty = description, counterparty
    save(session, item)
    return item


def suggest(client: TestClient, item: Transaction) -> dict[str, object] | None:
    response = client.get(f"{URL}/suggestion", params={"transaction_id": str(item.id)})
    assert response.status_code == 200, response.text
    body: dict[str, object] | None = response.json()
    return body


def test_suggestion_with_matches(
    user: TestClient, session: Session, account: Account, food: Category
) -> None:
    done = add(session, account, "CORNER SHOP 0123", food)
    similar = [add(session, account, f"Corner shop {number}") for number in (45, 67)]
    other = add(session, account, "Cinema")
    emptied = add(session, account, "Corner shop 89")
    emptied.hand_set_fields = ["category_id"]
    save(session, emptied)

    suggestion = suggest(user, done)

    assert suggestion == {
        "field": "description",
        "pattern": "CORNER SHOP",
        "category_id": str(food.id),
        "scope": None,
        "match_count": 2,
    }

    # The user accepts it, and applies it to what is already there.
    suggestion.pop("match_count")
    rule = user.post(URL, json=suggestion).json()
    response = user.post(f"{URL}/{rule['id']}/apply")

    assert (response.status_code, response.json()) == (200, {"changed": 2})
    session.expire_all()
    assert {item.category_id for item in similar} == {food.id}
    assert other.category_id is None
    assert emptied.category_id is None
    # Now a rule takes care of it.
    assert suggest(user, done) is None


def test_suggestion_without_matches(
    user: TestClient, session: Session, account: Account, food: Category
) -> None:
    done = add(session, account, "Card 12", food, counterparty="Corner Shop")
    done.hand_set_fields = ["category_id", "scope"]
    save(session, done)

    assert suggest(user, done) == {
        "field": "counterparty",
        "pattern": "Corner Shop",
        "category_id": str(food.id),
        "scope": "private",
        "match_count": 0,
    }


def test_nothing_to_suggest(
    user: TestClient, session: Session, account: Account, food: Category
) -> None:
    assert suggest(user, add(session, account, "0123 45", food)) is None


def test_refused_requests(user: TestClient, session: Session, account: Account) -> None:
    uncategorised = add(session, account, "Corner Shop")

    for transaction_id, status in ((uncategorised.id, 422), (uuid7(), 404)):
        params = {"transaction_id": str(transaction_id)}
        assert user.get(f"{URL}/suggestion", params=params).status_code == status
    assert user.post(f"{URL}/{uuid7()}/apply").status_code == 404
