from factories import make_bank_transaction, save
from fake_bank import FakeEnableBanking, link_bank, make_account_data
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Account, BankSession, BankSessionStatus, Scope, Transaction


def get_accounts(session: Session) -> dict[str | None, Account]:
    session.expire_all()
    accounts = session.scalars(select(Account))
    return {account.identification_hash: account for account in accounts}


def test_relinking_keeps_the_accounts(
    user: TestClient, session: Session, bank: FakeEnableBanking
) -> None:
    link_bank(user, bank)
    account = get_accounts(session)["one"]
    save(session, make_bank_transaction(account, -5_00))
    values = {"name": "Daily", "scope": "business"}
    user.put(f"/api/v1/accounts/{account.id}", json=values)
    before = (account.id, account.bank_account_id, account.bank_session_id)
    transactions = user.get("/api/v1/transactions").json()

    link_bank(user, bank)

    accounts = get_accounts(session)
    assert list(accounts) == ["one"]
    after = accounts["one"]
    assert (after.id, after.name, after.scope) == (before[0], "Daily", Scope.BUSINESS)
    # It is read with the new consent.
    assert after.bank_account_id != before[1]
    assert after.bank_session_id != before[2]
    assert user.get("/api/v1/transactions").json() == transactions
    assert session.scalars(select(Transaction)).one().account_id == before[0]
    statuses = {item.id: item.status for item in session.scalars(select(BankSession))}
    assert before[2] is not None
    assert after.bank_session_id is not None
    assert statuses[before[2]] is BankSessionStatus.CLOSED
    assert statuses[after.bank_session_id] is BankSessionStatus.ACTIVE


def test_other_accounts_stay_with_their_consent(
    user: TestClient, session: Session, bank: FakeEnableBanking
) -> None:
    bank.accounts = [make_account_data("one"), make_account_data("two")]
    link_bank(user, bank)
    old = get_accounts(session)["one"].bank_session_id

    # This time the user shares only one of them, and a new one.
    bank.accounts = [make_account_data("two"), make_account_data("three")]
    link_bank(user, bank)

    accounts = get_accounts(session)
    assert accounts.keys() == {"one", "two", "three"}
    assert accounts["one"].bank_session_id == old
    assert accounts["two"].bank_session_id == accounts["three"].bank_session_id != old
    sessions = session.scalars(select(BankSession))
    assert {item.status for item in sessions} == {BankSessionStatus.ACTIVE}


def test_account_that_the_bank_gives_twice(
    user: TestClient, session: Session, bank: FakeEnableBanking
) -> None:
    bank.accounts = [make_account_data("one"), make_account_data("one")]

    link_bank(user, bank)

    assert list(get_accounts(session)) == ["one"]
