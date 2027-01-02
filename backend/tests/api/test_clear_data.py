"""Deleting the transactions and the accounts, to start again."""

from datetime import date

import pytest
from factories import (
    make_account,
    make_bank_transaction,
    make_expense_category,
    make_income_category,
    make_snapshot,
    make_transaction,
    save,
)
from fake_bank import FakeEnableBanking, link_bank, make_transaction_data
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import (
    Account,
    BalanceSnapshot,
    BankLink,
    BankSession,
    Base,
    Category,
    InvoiceVat,
    MonthBudget,
    Transaction,
)
from backend.repositories.sync_lock import SyncLock

URL = "/api/v1/data"


def count(session: Session, model: type[Base]) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def clear(user: TestClient) -> list[str]:
    response = user.delete(URL)
    assert response.status_code == 200, response.text
    return list(response.json()["open_banks"])


def test_deletes_the_transactions_and_accounts(
    user: TestClient, session: Session
) -> None:
    one, two = make_account("One"), make_account("Two")
    food, vat = make_expense_category("Food"), make_expense_category("VAT")
    invoice = make_transaction(124_00, make_income_category("Projects"))
    payment = make_transaction(-20_00, vat)
    out, into = make_bank_transaction(one, -5_00), make_bank_transaction(two, 5_00)
    save(session, one, two, food, vat, invoice, payment, out, into)
    # Every link that a row can have to another one.
    out.is_transfer = into.is_transfer = True
    out.transfer_pair_id, into.transfer_pair_id = into.id, out.id
    invoice.vat = InvoiceVat(
        category_id=vat.id, amount=24_00, payment_id=payment.id, paid_amount=20_00
    )
    save(session, make_snapshot(one.id, date(2026, 1, 1), 10_00))
    rule = {"pattern": "shop", "category_id": str(food.id)}
    assert user.post("/api/v1/rules", json=rule).status_code == 201
    settings = user.get("/api/v1/settings").json()

    assert clear(user) == []

    for model in (Transaction, InvoiceVat, BalanceSnapshot, Account):
        assert count(session, model) == 0
    assert count(session, Category) == 3
    assert count(session, MonthBudget) == 2
    assert len(user.get("/api/v1/rules").json()) == 1
    assert user.get("/api/v1/settings").json() == settings
    # With nothing left, it still works.
    assert clear(user) == []


def test_ends_the_access_and_can_link_again(
    user: TestClient, session: Session, bank: FakeEnableBanking
) -> None:
    bank.transactions = {"one": [make_transaction_data("2026-03-10", "-5.00", "a")]}
    link_bank(user, bank)
    user.post("/api/v1/bank/sync")
    user.post("/api/v1/bank/link", json={"bank": "First Bank"})
    session_id = session.scalar(select(BankSession.provider_session_id))

    assert clear(user) == []
    assert bank.closed == [session_id]
    for model in (Account, BankSession, BankLink):
        assert count(session, model) == 0

    link_bank(user, bank)
    assert [item["added"] for item in user.post("/api/v1/bank/sync").json()] == [1]


@pytest.mark.parametrize(
    ("error", "open_banks"),
    [("ASPSP_ERROR", ["First Bank"]), ("EXPIRED_SESSION", [])],
)
def test_names_a_bank_that_stays_open(
    user: TestClient,
    session: Session,
    bank: FakeEnableBanking,
    error: str,
    open_banks: list[str],
) -> None:
    link_bank(user, bank)
    bank.error = error

    assert clear(user) == open_banks
    assert count(session, Account) == 0


def test_works_without_enable_banking(
    user: TestClient, app: FastAPI, bank: FakeEnableBanking
) -> None:
    link_bank(user, bank)
    app.state.bank_client = None

    assert clear(user) == ["First Bank"]


def test_waits_for_a_sync(user: TestClient, app: FastAPI, session: Session) -> None:
    save(session, make_transaction(-1_00))

    with SyncLock(app.state.engine).hold():
        assert user.delete(URL).status_code == 409

    assert count(session, Transaction) == 1


def test_needs_a_sign_in(client: TestClient) -> None:
    assert client.delete(URL).status_code == 401
