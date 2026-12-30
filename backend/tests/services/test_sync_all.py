from datetime import UTC, date, datetime, timedelta

import pytest
from factories import make_account, make_expense_category, save
from fake_bank import FakeEnableBanking, make_transaction_data
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session
from sync_service import make_sync_service

from backend.exceptions import SyncRunningError
from backend.models import (
    Account,
    BankSession,
    BankSessionStatus,
    Rule,
    Transaction,
)
from backend.repositories.sync_lock import SyncLock
from backend.services.bank_sync import BankSyncService

TODAY = date(2026, 3, 20)
NOW = datetime(2026, 3, 20, 12, tzinfo=UTC)


@pytest.fixture
def service(session: Session, bank: FakeEnableBanking) -> BankSyncService:
    return make_sync_service(session, bank)


def link(session: Session, bank: FakeEnableBanking, name: str) -> Account:
    """Save a linked account with one transaction at the bank."""
    bank_session = BankSession(
        provider_session_id=f"session-{name}",
        bank="Test Bank",
        valid_until=NOW + timedelta(days=1),
    )
    save(session, bank_session)
    account = make_account(name)
    account.bank_account_id = bank.open_account(name)
    account.bank_session_id = bank_session.id
    save(session, account)
    bank.transactions[name] = [make_transaction_data("2026-03-15", "-1", name)]
    return account


def get_status(session: Session, account: Account) -> BankSessionStatus:
    bank_session = session.get(BankSession, account.bank_session_id)
    assert bank_session is not None
    return bank_session.status


def test_one_failure_does_not_stop_the_others(
    service: BankSyncService, session: Session, bank: FakeEnableBanking
) -> None:
    accounts = [link(session, bank, name) for name in ("a", "b", "c")]
    save(session, make_account("not linked"))
    bank.errors["b"] = "ASPSP_ERROR"

    results = service.sync_all(TODAY, NOW)
    session.rollback()

    message = "Enable Banking refused the request: ASPSP_ERROR."
    assert [(item.name, item.added, item.error) for item in results] == [
        ("a", 1, None),
        ("b", 0, message),
        ("c", 1, None),
    ]
    assert [item.last_sync_error for item in accounts] == [None, message, None]
    assert [item.last_synced_at for item in accounts] == [NOW, None, NOW]
    assert get_status(session, accounts[1]) is BankSessionStatus.ACTIVE

    # A success clears the error.
    bank.errors.clear()
    assert [item.added for item in service.sync_all(TODAY, NOW)] == [0, 1, 0]
    assert accounts[1].last_sync_error is None


def test_failure_in_the_middle_is_rolled_back(
    service: BankSyncService,
    session: Session,
    bank: FakeEnableBanking,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    account = link(session, bank, "a")

    # The log shows lines of code, so the text is not on the line that raises.
    text = "private data"

    def fail(*_: object) -> None:
        raise RuntimeError(text)

    # The transactions are saved before the balance.
    monkeypatch.setattr(service, "save_balance", fail)
    (result,) = service.sync_all(TODAY, NOW)

    assert result.error is not None
    assert "Something went wrong" in result.error
    assert account.last_sync_error == result.error
    assert session.scalars(select(Transaction)).all() == []
    assert "RuntimeError" in caplog.text
    assert "sync_account" in caplog.text
    assert "private data" not in caplog.text + result.error


def test_consent_that_ended(
    service: BankSyncService, session: Session, bank: FakeEnableBanking
) -> None:
    by_date, by_bank = link(session, bank, "a"), link(session, bank, "b")
    bank_session = session.get(BankSession, by_date.bank_session_id)
    assert bank_session is not None
    bank_session.valid_until = NOW
    session.commit()
    bank.errors["b"] = "EXPIRED_SESSION"

    results = service.sync_all(TODAY, NOW)

    message = "The consent for this bank has ended. Link it again."
    assert [item.error for item in results] == [message, message]
    assert get_status(session, by_date) is BankSessionStatus.EXPIRED
    assert get_status(session, by_bank) is BankSessionStatus.EXPIRED
    # The bank is not asked again.
    bank.errors.clear()
    assert [item.error for item in service.sync_all(TODAY, NOW)] == [message, message]
    assert bank.periods == []


def test_only_one_sync_runs(service: BankSyncService, database: Engine) -> None:
    with SyncLock(database).hold() as is_mine:
        assert is_mine
        with pytest.raises(SyncRunningError):
            service.sync_all(TODAY, NOW)

    assert service.sync_all(TODAY, NOW) == []
    # A finished sync frees the lock.
    assert service.sync_all(TODAY, NOW) == []


def test_new_transactions_are_sorted(
    service: BankSyncService, session: Session, bank: FakeEnableBanking
) -> None:
    link(session, bank, "a")
    link(session, bank, "b")
    bank.transactions = {
        "a": [
            make_transaction_data("2026-03-15", "-5", "shop", "Corner Shop"),
            make_transaction_data("2026-03-15", "-50", "sent", "Top-up"),
        ],
        "b": [make_transaction_data("2026-03-16", "50", "received", "Top-up")],
    }
    food = make_expense_category("Food")
    save(session, food)
    for priority, pattern in enumerate(("shop", "top-up")):
        rule = Rule(priority=priority, pattern=pattern, category_id=food.id)
        save(session, rule)

    service.sync_all(TODAY, NOW)
    session.rollback()

    items = {item.amount: item for item in session.scalars(select(Transaction))}
    shop, sent, received = items[-5_00], items[-50_00], items[50_00]
    assert not shop.is_transfer
    # The rules ran before the transfers, so the transfer has a category too.
    assert {item.category_id for item in items.values()} == {food.id}
    assert sent.is_transfer
    assert sent.transfer_pair_id == received.id
    assert received.transfer_pair_id == sent.id


def test_rules_only_sort_new_transactions(
    service: BankSyncService, session: Session, bank: FakeEnableBanking
) -> None:
    link(session, bank, "a")
    service.sync_all(TODAY, NOW)
    food = make_expense_category("Food")
    save(session, food)
    save(session, Rule(priority=1, pattern="card", category_id=food.id))

    service.sync_all(TODAY, NOW)

    assert session.scalars(select(Transaction)).one().category_id is None
