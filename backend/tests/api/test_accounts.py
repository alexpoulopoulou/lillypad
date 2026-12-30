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

from backend.models import Scope

URL = "/api/v1/accounts"


def test_change(user: TestClient, session: Session) -> None:
    account = make_account(scope=Scope.PRIVATE)
    save(session, account)
    values = {"name": "Daily", "scope": "business"}

    response = user.put(f"{URL}/{account.id}", json=values)

    assert response.status_code == 200
    assert response.json() == values | {"id": str(account.id), "bank": "Test Bank"}
    card = user.get("/api/v1/balances").json()["accounts"][0]
    assert (card["name"], card["scope"]) == ("Daily", "business")


def test_new_scope_counts_for_its_transactions(
    user: TestClient, session: Session
) -> None:
    account, other = make_account("One"), make_account("Two")
    save(session, account, other)
    plain, scoped = make_expense_category("Plain"), make_expense_category("Scoped")
    scoped.default_scope = Scope.PRIVATE
    uncategorised = make_bank_transaction(account, -1)
    categorised = make_bank_transaction(account, -1, plain)
    from_category = make_bank_transaction(account, -1, scoped)
    by_hand = make_bank_transaction(account, -1)
    by_hand.hand_set_fields = ["scope"]
    elsewhere = make_bank_transaction(other, -1)
    save(session, uncategorised, categorised, from_category, by_hand, elsewhere)

    user.put(f"{URL}/{account.id}", json={"name": "One", "scope": "business"})

    session.expire_all()
    assert uncategorised.scope is categorised.scope is Scope.BUSINESS
    assert from_category.scope is by_hand.scope is elsewhere.scope is Scope.PRIVATE


@pytest.mark.parametrize("wrong", [{"name": " "}, {"scope": None}, {"bank": "Other"}])
def test_wrong_values(
    user: TestClient, session: Session, wrong: dict[str, object]
) -> None:
    account = make_account()
    save(session, account)
    values = {"name": "Daily", "scope": "business"} | wrong

    assert user.put(f"{URL}/{account.id}", json=values).status_code == 422


def test_unknown_account(user: TestClient) -> None:
    values = {"name": "Daily", "scope": "business"}

    assert user.put(f"{URL}/{uuid7()}", json=values).status_code == 404
