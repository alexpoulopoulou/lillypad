from datetime import date
from uuid import uuid7

import pytest
from factories import make_expense_category, make_transaction, save
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import BudgetOverride, Rule

URL = "/api/v1/categories"
FOOD = {
    "name": "Food",
    "type": "variable",
    "default_scope": "private",
    "monthly_budget": 100_00,
    "is_taxable": False,
    "income_source": None,
}
SALARY = {
    "name": "Salary",
    "type": "income",
    "default_scope": None,
    "monthly_budget": None,
    "is_taxable": True,
    "income_source": "employer",
}


def test_add_and_list(user: TestClient) -> None:
    salary, food = (user.post(URL, json=new) for new in (SALARY, FOOD))

    assert (salary.status_code, food.status_code) == (201, 201)
    assert food.json() == FOOD | {"id": food.json()["id"]}
    assert user.get(URL).json() == [food.json(), salary.json()]


def test_change(user: TestClient) -> None:
    created = user.post(URL, json=FOOD).json()
    # The same name in other letters is not a conflict with itself.
    new = FOOD | {"name": "FOOD", "type": "fixed", "monthly_budget": 0}

    response = user.put(f"{URL}/{created['id']}", json=new)

    assert response.status_code == 200
    assert user.get(URL).json() == [new | {"id": created["id"]}]


def test_name_is_unique(user: TestClient) -> None:
    user.post(URL, json=SALARY)
    created = user.post(URL, json=FOOD).json()
    taken = FOOD | {"name": " salary "}

    assert user.post(URL, json=taken).status_code == 409
    assert user.put(f"{URL}/{created['id']}", json=taken).status_code == 409
    assert [item["name"] for item in user.get(URL).json()] == ["Food", "Salary"]


@pytest.mark.parametrize(
    "wrong",
    [
        FOOD | {"name": " "},
        FOOD | {"monthly_budget": None},
        FOOD | {"monthly_budget": -1},
        FOOD | {"monthly_budget": 10**20},
        FOOD | {"is_taxable": True},
        FOOD | {"income_source": "other"},
        FOOD | {"type": "other"},
        FOOD | {"color": "blue"},
        SALARY | {"monthly_budget": 1},
        SALARY | {"income_source": None},
    ],
)
def test_wrong_values_are_refused(user: TestClient, wrong: dict[str, object]) -> None:
    created = user.post(URL, json=FOOD | {"name": "Existing"}).json()

    assert user.post(URL, json=wrong).status_code == 422
    assert user.put(f"{URL}/{created['id']}", json=wrong).status_code == 422
    assert user.get(URL).json() == [created]


def test_delete_keeps_the_transactions(user: TestClient, session: Session) -> None:
    food, other = make_expense_category("Food"), make_expense_category("Other")
    item, kept = make_transaction(-5_00, food), make_transaction(-1_00, other)
    item.hand_set_fields = ["category_id", "scope"]
    save(session, food, other, item, kept)
    month = date(2026, 1, 1)
    for category in (food, other):
        save(
            session,
            Rule(priority=1, pattern="shop", category_id=category.id),
            BudgetOverride(category_id=category.id, month=month, amount=1),
        )
    other_id = other.id

    assert user.delete(f"{URL}/{food.id}").status_code == 204

    assert [found["id"] for found in user.get(URL).json()] == [str(other_id)]
    session.expire_all()
    assert (item.category_id, item.amount) == (None, -5_00)
    # A rule can give it another category, but not another scope.
    assert item.hand_set_fields == ["scope"]
    assert kept.category_id == other_id
    assert [rule.category_id for rule in session.scalars(select(Rule))] == [other_id]
    overrides = session.scalars(select(BudgetOverride))
    assert [override.category_id for override in overrides] == [other_id]


def test_unknown_category(user: TestClient) -> None:
    url = f"{URL}/{uuid7()}"

    assert user.put(url, json=FOOD).status_code == 404
    assert user.delete(url).status_code == 404
