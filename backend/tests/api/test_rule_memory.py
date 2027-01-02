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

from backend.models import Account, Category, Scope, Transaction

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


@pytest.fixture
def fun(session: Session) -> Category:
    fun = make_expense_category("Fun")
    fun.default_scope = Scope.BUSINESS
    save(session, fun)
    return fun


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


def remember(client: TestClient, item: Transaction) -> dict[str, object]:
    response = client.post(f"{URL}/remember", json={"transaction_id": str(item.id)})
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


def read_rules(client: TestClient) -> list[tuple[str, str]]:
    return [(rule["pattern"], rule["category_id"]) for rule in client.get(URL).json()]


def test_remember_and_undo(
    user: TestClient, session: Session, account: Account, fun: Category
) -> None:
    done = add(session, account, "CORNER SHOP 0123", fun)
    similar = [add(session, account, f"Corner shop {number}") for number in (45, 67)]
    other = add(session, account, "Cinema")
    emptied = add(session, account, "Corner shop 89")
    emptied.hand_set_fields = ["category_id"]
    save(session, emptied)

    memory = remember(user, done)

    (rule,) = user.get(URL).json()
    assert memory["rule"] == rule
    assert rule == {
        "id": rule["id"],
        "field": "description",
        "pattern": "CORNER SHOP",
        "category_id": str(fun.id),
        "scope": None,
    }
    session.expire_all()
    assert {(item.category_id, item.scope) for item in similar} == {
        (fun.id, Scope.BUSINESS)
    }
    assert (other.category_id, emptied.category_id) == (None, None)
    # Now a rule takes care of it.
    assert remember(user, done) == {"rule": rule, "undo": None}

    # Somebody decides about one of them before the undo.
    similar[0].hand_set_fields = ["category_id"]
    session.commit()
    assert user.post(f"{URL}/forget", json=memory["undo"]).status_code == 204

    assert user.get(URL).json() == []
    session.expire_all()
    assert (done.category_id, similar[0].category_id) == (fun.id, fun.id)
    assert (similar[1].category_id, similar[1].scope) == (None, Scope.PRIVATE)
    assert user.post(f"{URL}/forget", json=memory["undo"]).status_code == 404


def test_another_category_changes_the_rule(
    user: TestClient, session: Session, account: Account, food: Category, fun: Category
) -> None:
    remember(user, add(session, account, "Card 1", food, "Corner Shop"))
    later = add(session, account, "Card 2", fun, "CORNER SHOP")
    later.hand_set_fields = ["category_id", "scope"]
    save(session, later)

    memory = remember(user, later)

    assert read_rules(user) == [("Corner Shop", str(fun.id))]
    assert user.get(URL).json()[0]["scope"] == "private"
    user.post(f"{URL}/forget", json=memory["undo"]).raise_for_status()
    assert read_rules(user) == [("Corner Shop", str(food.id))]
    assert user.get(URL).json()[0]["scope"] is None


def test_rule_for_a_part_of_the_text_stays(
    user: TestClient, session: Session, account: Account, food: Category, fun: Category
) -> None:
    for pattern in ("Bakery", "shop"):
        values = {"pattern": pattern, "category_id": str(food.id)}
        user.post(URL, json=values).raise_for_status()

    remember(user, add(session, account, "Card 1", fun, "Toy Shop"))

    assert read_rules(user) == [
        ("Bakery", str(food.id)),
        ("Toy Shop", str(fun.id)),
        ("shop", str(food.id)),
    ]


def test_no_text_to_recognise(
    user: TestClient, session: Session, account: Account, food: Category
) -> None:
    item = add(session, account, "0123 45", food)

    assert remember(user, item) == {"rule": None, "undo": None}
    assert user.get(URL).json() == []


def test_refused_requests(
    user: TestClient, session: Session, account: Account, food: Category
) -> None:
    uncategorised = add(session, account, "Corner Shop")
    transfer = add(session, account, "Corner Shop", food)
    transfer.is_transfer = True
    cash = make_transaction(-1_00, food)
    save(session, transfer, cash)

    for transaction_id, status in (
        (uncategorised.id, 422),
        (transfer.id, 422),
        (cash.id, 422),
        (uuid7(), 404),
    ):
        body = {"transaction_id": str(transaction_id)}
        assert user.post(f"{URL}/remember", json=body).status_code == status


def test_undo_needs_the_previous_category(
    user: TestClient, session: Session, account: Account, food: Category
) -> None:
    memory = remember(user, add(session, account, "Corner Shop", food))
    undo = memory["undo"]
    assert isinstance(undo, dict)
    undo["previous"] = {"category_id": str(uuid7()), "scope": None}

    assert user.post(f"{URL}/forget", json=undo).status_code == 422
