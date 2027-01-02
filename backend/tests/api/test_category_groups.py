from uuid import uuid7

from factories import make_expense_category, save
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

URL = "/api/v1/category-groups"
CATEGORIES = "/api/v1/categories"
FOOD = {"name": "Food", "type": "variable", "monthly_budget": 100_00}


def test_add_rename_and_list(user: TestClient) -> None:
    home, fun = (user.post(URL, json={"name": name}) for name in ("Home", " Fun "))
    assert (home.status_code, fun.status_code) == (201, 201)
    assert user.get(URL).json() == [fun.json(), home.json()]

    # The same name in other letters is not a conflict with itself.
    renamed = user.put(f"{URL}/{fun.json()['id']}", json={"name": "FUN"})

    assert renamed.json() == {"id": fun.json()["id"], "name": "FUN"}
    assert user.post(URL, json={"name": "home"}).status_code == 409
    assert user.post(URL, json={"name": " "}).status_code == 422


def test_category_in_a_group(user: TestClient) -> None:
    group = user.post(URL, json={"name": "Home"}).json()
    other = user.post(URL, json={"name": "Fun"}).json()

    category = user.post(CATEGORIES, json=FOOD | {"group_id": group["id"]}).json()
    assert category["group"] == group

    url = f"{CATEGORIES}/{category['id']}"
    moved = user.put(url, json=FOOD | {"group_id": other["id"]})
    assert moved.json()["group"] == other
    unknown = user.put(url, json=FOOD | {"group_id": str(uuid7())})
    assert unknown.status_code == 404
    assert user.put(url, json=FOOD).json()["group"] is None


def test_overview_has_the_groups(user: TestClient) -> None:
    group = user.post(URL, json={"name": "Home"}).json()
    user.post(CATEGORIES, json=FOOD | {"group_id": group["id"]})

    rows = user.get("/api/v1/overview").json()["budget"]["categories"]

    assert [(row["name"], row["group"]) for row in rows] == [
        ("Food", "Home"),
        (None, None),
    ]


def test_delete_keeps_the_categories(user: TestClient, session: Session) -> None:
    group = user.post(URL, json={"name": "Home"}).json()
    user.post(CATEGORIES, json=FOOD | {"group_id": group["id"]})
    save(session, make_expense_category("Other"))

    assert user.delete(f"{URL}/{group['id']}").status_code == 204

    assert user.get(URL).json() == []
    categories = user.get(CATEGORIES).json()
    assert [(item["name"], item["group"]) for item in categories] == [
        ("Food", None),
        ("Other", None),
    ]


def test_unknown_group(user: TestClient) -> None:
    url = f"{URL}/{uuid7()}"

    assert user.put(url, json={"name": "Home"}).status_code == 404
    assert user.delete(url).status_code == 404
