from datetime import UTC, date, datetime, timedelta

import pytest
from factories import make_account, save
from fake_bank import FakeEnableBanking, make_transaction_data
from sqlalchemy import select
from sqlalchemy.orm import Session
from sync_service import make_sync_service

from backend.exceptions import BankConnectionError
from backend.models import Account, BalanceSnapshot, Transaction
from backend.services.bank_sync import BankSyncService

TODAY = date(2026, 3, 20)
NOW = datetime(2026, 3, 20, 12, tzinfo=UTC)


@pytest.fixture
def service(session: Session, bank: FakeEnableBanking) -> BankSyncService:
    return make_sync_service(session, bank)


@pytest.fixture
def account(session: Session, bank: FakeEnableBanking) -> Account:
    bank.balances["one"] = "100.50"
    bank.transactions["one"] = [
        make_transaction_data("2026-03-09", "-1", "too early"),
        make_transaction_data("2026-03-10", "-2", "first"),
        make_transaction_data("2026-03-20", "-3"),
        make_transaction_data("2026-03-20", "-3"),
    ]
    account = make_account()
    account.bank_account_id = bank.open_account("one")
    save(session, account)
    return account


def test_first_sync_starts_with_the_month(
    service: BankSyncService,
    session: Session,
    bank: FakeEnableBanking,
    account: Account,
) -> None:
    added = service.sync_account(account, TODAY, NOW)
    # The service committed, so this undoes nothing.
    session.rollback()

    assert bank.periods == [("2026-03-10", "2026-03-20")]
    assert sorted(item.amount for item in added) == [-3_00, -3_00, -2_00]
    snapshot = session.scalars(select(BalanceSnapshot)).one()
    assert (snapshot.date, snapshot.amount) == (TODAY, 100_50)
    assert account.last_synced_at == NOW


def test_second_sync_on_the_same_day(
    service: BankSyncService,
    session: Session,
    bank: FakeEnableBanking,
    account: Account,
) -> None:
    service.sync_account(account, TODAY, NOW)
    bank.balances["one"] = "90"
    bank.transactions["one"].append(make_transaction_data("2026-03-20", "-4"))

    added = service.sync_account(account, TODAY, NOW + timedelta(hours=1))

    assert [item.amount for item in added] == [-4_00]
    assert len(session.scalars(select(Transaction)).all()) == 4
    assert session.scalars(select(BalanceSnapshot)).one().amount == 90_00


def test_later_sync_starts_five_days_before_the_last(
    service: BankSyncService, bank: FakeEnableBanking, account: Account
) -> None:
    # It is already 21 March in Athens.
    late = datetime(2026, 3, 20, 23, tzinfo=UTC)
    service.sync_account(account, TODAY, late)
    bank.transactions["one"].append(
        make_transaction_data("2026-03-16", "-5", "booked late")
    )

    added = service.sync_account(account, date(2026, 4, 25), NOW)

    assert bank.periods[-1] == ("2026-03-16", "2026-04-25")
    assert [item.amount for item in added] == [-5_00]


def test_failure_saves_nothing(
    service: BankSyncService,
    session: Session,
    bank: FakeEnableBanking,
    account: Account,
) -> None:
    bank.errors["one"] = "ASPSP_ERROR"

    with pytest.raises(BankConnectionError):
        service.sync_account(account, TODAY, NOW)

    session.rollback()
    assert account.last_synced_at is None
    assert session.scalars(select(Transaction)).all() == []
