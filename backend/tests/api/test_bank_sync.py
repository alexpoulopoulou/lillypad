from fake_bank import (
    FakeEnableBanking,
    link_bank,
    make_account_data,
    make_transaction_data,
)
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from backend.repositories.sync_lock import SyncLock

URL = "/api/v1/bank/sync"


def test_sync(user: TestClient, bank: FakeEnableBanking) -> None:
    bank.balances["one"] = "100"
    bank.transactions["one"] = [make_transaction_data("2026-03-15", "-5", "1")]
    link_bank(user, bank)
    account_id = user.get("/api/v1/balances").json()["accounts"][0]["account_id"]
    result = {"account_id": account_id, "name": "Everyday 1234", "error": None}

    first, second = user.post(URL), user.post(URL)

    assert (first.status_code, first.json()) == (200, [result | {"added": 1}])
    assert second.json() == [result | {"added": 0}]
    assert user.get("/api/v1/balances").json()["total"] == 100_00
    assert user.get("/api/v1/transactions").json()["total"] == 1

    # A new consent for the same bank doesn't copy anything.
    link_bank(user, bank)
    assert user.post(URL).json() == [result | {"added": 0}]
    assert user.get("/api/v1/transactions").json()["total"] == 1


def test_failed_account(user: TestClient, bank: FakeEnableBanking) -> None:
    bank.accounts = [
        make_account_data("one", details="One"),
        make_account_data("two", details="Two"),
    ]
    bank.errors["one"] = "ASPSP_ERROR"
    link_bank(user, bank)

    response = user.post(URL)

    assert response.status_code == 200
    assert [(item["name"], item["error"]) for item in response.json()] == [
        ("One 1234", "Enable Banking refused the request: ASPSP_ERROR."),
        ("Two 1234", None),
    ]


def test_running_sync(user: TestClient, database: Engine) -> None:
    with SyncLock(database).hold():
        response = user.post(URL)

    assert response.status_code == 409
    assert response.json()["detail"] == "A sync is already running."


def test_no_linked_account(user: TestClient) -> None:
    assert user.post(URL).json() == []


def test_cash_is_spent_when_it_is_added(
    user: TestClient, bank: FakeEnableBanking
) -> None:
    def read() -> tuple[int, int, int]:
        """Return the balance, the expenses and the savings."""
        overview = user.get("/api/v1/overview").json()
        balance = user.get("/api/v1/balances").json()["total"]
        return balance, overview["expenses"]["total"], overview["savings"]["total"]

    bank.balances["one"] = "100"
    link_bank(user, bank)
    user.post(URL)
    assert read() == (100_00, 0, 0)

    bank.balances["one"] = "50"
    withdrawal = make_transaction_data("2026-03-15", "-50", "1")
    withdrawal["bank_transaction_code"] = {"sub_code": "CashWithdrawal"}
    bank.transactions["one"] = [withdrawal]
    user.post(URL)
    assert read() == (50_00, 0, 0)

    cash = {"booking_date": "2026-03-15", "amount": -12_50, "scope": "private"}
    assert user.post("/api/v1/transactions", json=cash).is_success
    assert read() == (50_00, 12_50, -12_50)
