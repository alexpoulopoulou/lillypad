from uuid import uuid7

import pytest
from factories import make_expense_category, save
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import Category

URL = "/api/v1/rules"


@pytest.fixture
def food(session: Session) -> Category:
    food = make_expense_category("Food")
    save(session, food)
    return food


def add(client: TestClient, category: Category, pattern: str) -> dict[str, object]:
    new = {"pattern": pattern, "category_id": str(category.id)}
    response = client.post(URL, json=new)
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_new_rule_comes_last(user: TestClient, food: Category) -> None:
    first, second = add(user, food, " Shop "), add(user, food, "Bakery")

    assert first == {
        "id": first["id"],
        "field": "any",
        "pattern": "Shop",
        "category_id": str(food.id),
        "scope": None,
    }
    assert user.get(URL).json() == [first, second]


def test_change_keeps_the_place(user: TestClient, food: Category) -> None:
    first, second = add(user, food, "Shop"), add(user, food, "Bakery")
    new = {
        "field": "counterparty",
        "pattern": "Market",
        "category_id": str(food.id),
        "scope": "business",
    }

    response = user.put(f"{URL}/{first['id']}", json=new)

    assert (response.status_code, response.json()) == (200, new | {"id": first["id"]})
    assert user.get(URL).json() == [response.json(), second]


def test_delete(user: TestClient, food: Category) -> None:
    first, second = add(user, food, "Shop"), add(user, food, "Bakery")

    assert user.delete(f"{URL}/{first['id']}").status_code == 204

    assert user.get(URL).json() == [second]


def test_reorder(user: TestClient, food: Category) -> None:
    one, two, three = (add(user, food, name) for name in ("One", "Two", "Three"))
    order = [three["id"], one["id"], two["id"]]

    response = user.put(f"{URL}/order", json={"rule_ids": order})

    assert (response.status_code, response.json()) == (200, [three, one, two])
    four = add(user, food, "Four")
    assert user.get(URL).json() == [three, one, two, four]


def test_order_needs_every_rule_once(user: TestClient, food: Category) -> None:
    one, two = add(user, food, "One")["id"], add(user, food, "Two")["id"]

    for wrong in ([], [one], [one, one], [one, two, two], [one, str(uuid7())]):
        response = user.put(f"{URL}/order", json={"rule_ids": wrong})
        assert response.status_code == 422, wrong


@pytest.mark.parametrize(
    "wrong",
    [
        {"pattern": " "},
        # Only an accent, without a letter.
        {"pattern": "\u0301"},
        {"category_id": str(uuid7())},
        {"field": "note"},
        {"priority": 1},
    ],
)
def test_wrong_values_are_refused(
    user: TestClient, food: Category, wrong: dict[str, object]
) -> None:
    created = add(user, food, "Shop")
    values = {"pattern": "Bakery", "category_id": str(food.id)} | wrong

    assert user.post(URL, json=values).status_code == 422
    assert user.put(f"{URL}/{created['id']}", json=values).status_code == 422
    assert user.get(URL).json() == [created]


def test_unknown_rule(user: TestClient, food: Category) -> None:
    url = f"{URL}/{uuid7()}"
    values = {"pattern": "Shop", "category_id": str(food.id)}

    assert user.put(url, json=values).status_code == 404
    assert user.delete(url).status_code == 404
