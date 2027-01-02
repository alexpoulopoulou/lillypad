"""The cash that is left, from the withdrawal to what it paid for."""

from typing import Any

import pytest
from factories import make_account, make_bank_transaction, save
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import Account, Transaction

URL = "/api/v1/transactions"


@pytest.fixture
def account(session: Session) -> Account:
    account = make_account()
    save(session, account)
    return account


def add(session: Session, account: Account, amount: int) -> Transaction:
    item = make_bank_transaction(account, amount)
    save(session, item)
    return item


def change(user: TestClient, item: Transaction, **values: Any) -> dict[str, Any]:
    response = user.patch(f"{URL}/{item.id}", json=values)
    assert response.status_code == 200, response.text
    return dict(response.json())


def cash(user: TestClient) -> Any:
    return user.get("/api/v1/balances").json()["cash"]


def add_entry(user: TestClient, amount: int, **values: Any) -> None:
    new = {"booking_date": "2026-01-15", "amount": amount, "scope": "private"}
    assert user.post(URL, json=new | values).status_code == 201


def test_withdrawals_add_and_payments_take_off(
    user: TestClient, session: Session, account: Account
) -> None:
    assert cash(user) == 0
    withdrawal = add(session, account, -50_00)
    change(user, withdrawal, is_transfer=True, is_cash=True)
    assert cash(user) == 50_00

    add_entry(user, -12_50)
    # This one left the account, and not the wallet.
    add_entry(user, -7_00, account_id=str(account.id))
    assert cash(user) == 37_50

    paid_in = add(session, account, 30_00)
    change(user, paid_in, is_transfer=True, is_cash=True)
    assert cash(user) == 7_50
    # Today is in March.
    add_entry(user, -1_00, booking_date="2026-04-01")
    assert cash(user) == 7_50


def test_other_transfers_are_not_cash(
    user: TestClient, session: Session, account: Account
) -> None:
    change(user, add(session, account, -50_00), is_transfer=True)

    assert cash(user) == 0


def test_is_no_cash_without_the_transfer(
    user: TestClient, session: Session, account: Account
) -> None:
    item = add(session, account, -50_00)
    change(user, item, is_transfer=True, is_cash=True)

    assert change(user, item, is_transfer=False)["is_cash"] is False
    assert cash(user) == 0


def test_only_a_transfer_of_an_account_is_cash(
    user: TestClient, session: Session, account: Account
) -> None:
    item = add(session, account, -50_00)
    assert user.patch(f"{URL}/{item.id}", json={"is_cash": True}).status_code == 422

    add_entry(user, -1_00)
    items = user.get(URL).json()["items"]
    [entry] = [item for item in items if item["account_id"] is None]
    body = {"is_transfer": True, "is_cash": True}
    assert user.patch(f"{URL}/{entry['id']}", json=body).status_code == 422


def test_cash_has_no_other_side(
    user: TestClient, session: Session, account: Account
) -> None:
    other_account = make_account("Two")
    save(session, other_account)
    item, other = add(session, account, -50_00), add(session, other_account, 50_00)
    item.is_transfer = other.is_transfer = True
    save(session, item, other)
    item.transfer_pair_id, other.transfer_pair_id = other.id, item.id
    save(session, item, other)

    change(user, item, is_cash=True)

    session.expire_all()
    assert other.transfer_pair_id is None
    assert not other.is_transfer
