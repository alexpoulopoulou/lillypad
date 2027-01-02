"""Ending the access to a bank, and linking it again."""

from typing import Any

import pytest
from factories import make_account, save
from fake_bank import FakeEnableBanking, link_bank, make_transaction_data
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import BankSession
from backend.repositories.sync_lock import SyncLock

URL = "/api/v1/bank/disconnect"
BANK = {"bank": "First Bank"}


def get_cards(user: TestClient) -> list[dict[str, Any]]:
    return list(user.get("/api/v1/balances").json()["accounts"])


def sync(user: TestClient) -> list[int]:
    return [item["added"] for item in user.post("/api/v1/bank/sync").json()]


def test_keeps_the_data_and_can_link_again(
    user: TestClient, session: Session, bank: FakeEnableBanking
) -> None:
    first = make_transaction_data("2026-03-18", "-5.00", "a")
    bank.transactions, bank.balances = {"one": [first]}, {"one": "100.00"}
    link_bank(user, bank)
    assert sync(user) == [1]
    session_id = session.scalar(select(BankSession.provider_session_id))
    [before] = get_cards(user)

    response = user.post(URL, json=BANK)

    assert (response.status_code, response.json()) == (200, {"is_open": False})
    assert bank.closed == [session_id]
    assert get_cards(user) == [before | {"consent": None}]
    assert user.get("/api/v1/transactions").json()["total"] == 1
    assert sync(user) == []

    bank.transactions["one"].append(make_transaction_data("2026-03-19", "-6.00", "b"))
    link_bank(user, bank)
    assert sync(user) == [1]
    assert [card["account_id"] for card in get_cards(user)] == [before["account_id"]]


def test_ends_an_older_link_too(user: TestClient, bank: FakeEnableBanking) -> None:
    link_bank(user, bank)
    link_bank(user, bank)

    user.post(URL, json=BANK)

    assert len(set(bank.closed)) == 2


def test_leaves_another_bank_linked(user: TestClient, bank: FakeEnableBanking) -> None:
    link_bank(user, bank)
    bank.accounts[0]["identification_hash"] = "two"
    link_bank(user, bank, bank="Short Bank")

    user.post(URL, json=BANK)

    linked = {card["bank"]: card["consent"] is not None for card in get_cards(user)}
    assert linked == {"First Bank": False, "Short Bank": True}
    assert len(bank.closed) == 1


def test_forgets_why_the_last_sync_failed(
    user: TestClient, bank: FakeEnableBanking
) -> None:
    link_bank(user, bank)
    bank.errors["one"] = "ASPSP_ERROR"
    sync(user)
    assert get_cards(user)[0]["last_sync_error"]

    user.post(URL, json=BANK)

    assert get_cards(user)[0]["last_sync_error"] is None


@pytest.mark.parametrize(
    ("error", "is_open"), [("ASPSP_ERROR", True), ("EXPIRED_SESSION", False)]
)
def test_stops_reading_also_if_the_bank_fails(
    user: TestClient, bank: FakeEnableBanking, error: str, is_open: bool
) -> None:
    link_bank(user, bank)
    bank.error = error

    assert user.post(URL, json=BANK).json() == {"is_open": is_open}
    assert get_cards(user)[0]["consent"] is None


def test_refuses_a_bank_that_is_not_linked(user: TestClient, session: Session) -> None:
    save(session, make_account())

    assert user.post(URL, json={"bank": "Test Bank"}).status_code == 422
    assert user.post(URL, json={"bank": "No Bank"}).status_code == 422


def test_waits_for_a_sync(
    user: TestClient, app: FastAPI, bank: FakeEnableBanking
) -> None:
    link_bank(user, bank)

    with SyncLock(app.state.engine).hold():
        assert user.post(URL, json=BANK).status_code == 409

    assert get_cards(user)[0]["consent"] is not None
