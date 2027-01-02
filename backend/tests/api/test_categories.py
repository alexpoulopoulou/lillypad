from uuid import uuid7

import pytest
from factories import make_expense_category, make_transaction, save
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import MonthBudget, Rule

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


# What the API gives for them in March 2026.
FOOD_ITEM = {
    "name": "Food",
    "type": "variable",
    "group": None,
    "default_scope": "private",
    "budgets": [{"month": "2026-03-01", "amount": 100_00}],
    "is_taxable": False,
    "income_source": None,
    "is_vat": False,
}


def test_add_and_list(user: TestClient) -> None:
    salary, food = (user.post(URL, json=new) for new in (SALARY, FOOD))

    assert (salary.status_code, food.status_code) == (201, 201)
    assert food.json() == FOOD_ITEM | {"id": food.json()["id"]}
    assert salary.json()["budgets"] == []
    assert user.get(URL).json() == [food.json(), salary.json()]


def test_change(user: TestClient) -> None:
    created = user.post(URL, json=FOOD).json()
    # The same name in other letters is not a conflict with itself.
    new = FOOD | {"name": "FOOD", "type": "fixed", "monthly_budget": 0}

    response = user.put(f"{URL}/{created['id']}", json=new)

    assert response.status_code == 200
    assert user.get(URL).json() == [
        created
        | {"name": "FOOD", "type": "fixed"}
        | {
            "budgets": [
                {"month": "2026-02-01", "amount": 100_00},
                {"month": "2026-03-01", "amount": 0},
            ]
        }
    ]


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
        SALARY | {"group_id": str(uuid7())},
        SALARY | {"budget_month": "2026-03-01"},
        FOOD | {"budget_month": "2026-03-02"},
        FOOD | {"type": "fixed", "budget_month": "2026-03-01"},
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
    for category in (food, other):
        save(
            session,
            Rule(priority=1, pattern="shop", category_id=category.id),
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
    budgets = session.scalars(select(MonthBudget))
    assert [budget.category_id for budget in budgets] == [other_id]


def test_unknown_category(user: TestClient) -> None:
    url = f"{URL}/{uuid7()}"

    assert user.put(url, json=FOOD).status_code == 404
    assert user.delete(url).status_code == 404


class Plan:
    """A category in the API, and what the Overview says is planned for it.

    Today is 20 March 2026, and the months start on the 10th.
    """

    def __init__(self, user: TestClient, **values: object) -> None:
        self.user = user
        self.values = FOOD | values
        self.id = user.post(URL, json=self.values).json()["id"]

    def change(self, **values: object) -> None:
        response = self.user.put(f"{URL}/{self.id}", json=self.values | values)
        assert response.status_code == 200, response.json()

    def read(self) -> list[int]:
        """Return the amounts from January to May."""
        days = [f"2026-0{month}-10" for month in range(1, 6)]
        bodies = [
            self.user.get("/api/v1/overview", params={"from": day, "to": day}).json()
            for day in days
        ]
        return [body["budget"]["total"]["planned"] for body in bodies]


def test_fixed_budget_counts_from_this_month(user: TestClient) -> None:
    plan = Plan(user, type="fixed")
    assert plan.read() == [100_00] * 5

    plan.change(name="Rent", type="fixed")
    plan.change(type="fixed", monthly_budget=150_00)
    assert plan.read() == [100_00, 100_00, 150_00, 150_00, 150_00]

    # A second change in one month replaces the first one.
    plan.change(type="fixed", monthly_budget=200_00)
    assert plan.read() == [100_00, 100_00, 200_00, 200_00, 200_00]


def test_variable_budget_is_for_one_month(user: TestClient) -> None:
    plan = Plan(user)

    # This month, which is the default. The next ones start from it.
    plan.change(monthly_budget=3_00)
    assert plan.read() == [100_00, 100_00, 3_00, 3_00, 3_00]

    # Months that began already never follow another one.
    plan.change(budget_month="2026-02-01", monthly_budget=2_00)
    assert plan.read() == [100_00, 2_00, 3_00, 3_00, 3_00]
    plan.change(budget_month="2026-01-01", monthly_budget=1_00)
    assert plan.read() == [1_00, 2_00, 3_00, 3_00, 3_00]

    # Months to come follow the one before them, until they have their own.
    plan.change(budget_month="2026-04-01", monthly_budget=4_00)
    assert plan.read() == [1_00, 2_00, 3_00, 4_00, 4_00]
    plan.change(monthly_budget=5_00)
    assert plan.read() == [1_00, 2_00, 5_00, 4_00, 4_00]


def test_change_in_the_past_leaves_this_month(user: TestClient) -> None:
    plan = Plan(user, budget_month="2026-01-01")

    plan.change(budget_month="2026-02-01", monthly_budget=2_00)

    assert plan.read() == [100_00, 2_00, 100_00, 100_00, 100_00]


def test_type_changes(user: TestClient, session: Session) -> None:
    plan = Plan(user)
    plan.change(budget_month="2026-02-01", monthly_budget=2_00)
    plan.change(budget_month="2026-04-01", monthly_budget=4_00)

    # A fixed one is the same in every month to come.
    plan.change(type="fixed")
    assert plan.read() == [100_00, 2_00, 100_00, 100_00, 100_00]

    user.put(f"{URL}/{plan.id}", json=SALARY).raise_for_status()
    assert session.scalars(select(MonthBudget)).all() == []
    plan.change()
    assert plan.read() == [100_00] * 5
