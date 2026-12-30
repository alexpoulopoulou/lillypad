from datetime import UTC, datetime, timedelta

import pytest
from factories import make_account, save
from fake_bank import FakeEnableBanking, link_bank
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import BankSession, BankSessionStatus

URL = "/api/v1/balances"
NOW = datetime(2026, 3, 20, 12, tzinfo=UTC)


def get_card(client: TestClient) -> dict[str, object]:
    (card,) = client.get(URL).json()["accounts"]
    assert isinstance(card, dict)
    return card


def test_healthy_account(user: TestClient, bank: FakeEnableBanking) -> None:
    link_bank(user, bank)
    assert get_card(user)["last_synced_at"] is None

    user.post("/api/v1/bank/sync")

    card = get_card(user)
    assert datetime.fromisoformat(str(card["last_synced_at"])) == NOW
    assert card["last_sync_error"] is None
    consent = card["consent"]
    assert isinstance(consent, dict)
    assert consent["status"] == "healthy"
    valid_until = datetime.fromisoformat(consent["valid_until"])
    assert valid_until == NOW + timedelta(days=180)


@pytest.mark.parametrize(
    ("left", "status", "expected"),
    [
        (timedelta(days=14, seconds=1), BankSessionStatus.ACTIVE, "healthy"),
        (timedelta(days=14), BankSessionStatus.ACTIVE, "expiring"),
        (timedelta(seconds=1), BankSessionStatus.ACTIVE, "expiring"),
        (timedelta(0), BankSessionStatus.ACTIVE, "expired"),
        # The bank ended it early.
        (timedelta(days=100), BankSessionStatus.EXPIRED, "expired"),
    ],
)
def test_consent_status(
    user: TestClient,
    session: Session,
    bank: FakeEnableBanking,
    left: timedelta,
    status: BankSessionStatus,
    expected: str,
) -> None:
    link_bank(user, bank)
    bank_session = session.scalars(select(BankSession)).one()
    bank_session.valid_until, bank_session.status = NOW + left, status
    session.commit()

    consent = get_card(user)["consent"]

    assert isinstance(consent, dict)
    assert consent["status"] == expected


def test_failed_account(user: TestClient, bank: FakeEnableBanking) -> None:
    link_bank(user, bank)
    user.post("/api/v1/bank/sync")
    bank.errors["one"] = "ASPSP_ERROR"

    user.post("/api/v1/bank/sync")

    card = get_card(user)
    assert "ASPSP_ERROR" in str(card["last_sync_error"])
    # The last success stays.
    assert card["last_synced_at"] is not None


def test_account_without_a_bank(user: TestClient, session: Session) -> None:
    save(session, make_account())

    card = get_card(user)

    assert (card["last_synced_at"], card["last_sync_error"]) == (None, None)
    assert card["consent"] is None
