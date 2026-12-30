from datetime import UTC, datetime, timedelta

import pytest
from fake_bank import FakeEnableBanking, link_bank, make_account_data
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Account, BankLink, BankSession, Scope

URL = "/api/v1/bank/callback"
NOW = datetime(2026, 3, 20, 12, tzinfo=UTC)


@pytest.fixture
def answer(user: TestClient, bank: FakeEnableBanking) -> dict[str, str]:
    """Start a link, and give what the bank sends back."""
    user.post("/api/v1/bank/link", json={"bank": "First Bank"})
    return bank.approve()


def test_success(
    user: TestClient,
    session: Session,
    bank: FakeEnableBanking,
    answer: dict[str, str],
) -> None:
    bank.accounts = [
        make_account_data("one"),
        make_account_data("two", details=None, product="Business", usage="ORGA"),
        make_account_data("three", details=None, account_id=None, currency="XXX"),
        make_account_data("dollars", currency="USD"),
    ]

    response = user.get(URL, params=answer)

    assert (response.status_code, response.headers["location"]) == (
        303,
        "/settings/accounts?linked=true",
    )
    bank_session = session.scalars(select(BankSession)).one()
    assert bank_session.bank == "First Bank"
    assert bank_session.valid_until == NOW + timedelta(days=180)
    accounts = session.scalars(select(Account).order_by(Account.name)).all()
    # The name of the holder is never used.
    assert [(account.name, account.scope) for account in accounts] == [
        ("Business 1234", Scope.BUSINESS),
        ("Everyday 1234", Scope.PRIVATE),
        ("First Bank", Scope.PRIVATE),
    ]
    assert {account.bank_session_id for account in accounts} == {bank_session.id}
    assert {account.bank for account in accounts} == {"First Bank"}
    assert all(account.bank_account_id for account in accounts)
    cards = user.get("/api/v1/balances").json()["accounts"]
    assert len(cards) == 3


def test_business_customer(
    user: TestClient, session: Session, bank: FakeEnableBanking
) -> None:
    link_bank(user, bank, customer_type="business")

    assert session.scalars(select(Account)).one().scope is Scope.BUSINESS


def check_refused(
    client: TestClient, session: Session, params: dict[str, str], reason: str
) -> None:
    before = len(session.scalars(select(Account)).all())
    response = client.get(URL, params=params)
    # The whole URL, so nothing from the bank is in it.
    assert (response.status_code, response.headers["location"]) == (
        303,
        f"/settings/accounts?error={reason}",
    )
    assert len(session.scalars(select(Account)).all()) == before


def test_wrong_state(
    user: TestClient, session: Session, answer: dict[str, str]
) -> None:
    check_refused(user, session, answer | {"state": "other"}, "expired")

    # The right one still works.
    assert user.get(URL, params=answer).headers["location"].endswith("linked=true")


def test_state_works_once(
    user: TestClient, session: Session, answer: dict[str, str]
) -> None:
    assert user.get(URL, params=answer).status_code == 303

    check_refused(user, session, answer, "expired")


def test_expired_state(
    user: TestClient, session: Session, answer: dict[str, str]
) -> None:
    session.scalars(select(BankLink)).one().expires_at = NOW
    session.commit()

    check_refused(user, session, answer, "expired")


def test_refusal_at_the_bank(
    user: TestClient, session: Session, answer: dict[str, str]
) -> None:
    refusal = {
        "state": answer["state"],
        "error": "access_denied",
        "error_description": "Text from outside",
    }

    check_refused(user, session, refusal, "refused")
    # The state is used now.
    check_refused(user, session, answer, "expired")


@pytest.mark.parametrize(
    "accounts", [[], [make_account_data("dollars", currency="USD")]]
)
def test_no_account(
    user: TestClient,
    session: Session,
    bank: FakeEnableBanking,
    answer: dict[str, str],
    accounts: list[dict[str, object]],
) -> None:
    bank.accounts = accounts

    check_refused(user, session, answer, "no_account")
    assert session.scalars(select(BankSession)).all() == []


def test_wrong_code(
    user: TestClient,
    session: Session,
    answer: dict[str, str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    check_refused(user, session, answer | {"code": "other"}, "unavailable")

    assert "WRONG_AUTHORIZATION_CODE" in caplog.text


def test_signed_out_visitor(client: TestClient) -> None:
    params = {"state": "a", "code": "b"}

    assert client.get(URL, params=params).status_code == 401
