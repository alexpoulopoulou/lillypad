from dataclasses import replace
from datetime import date

import pytest
from factories import make_account, make_expense_category, save
from fake_bank import FakeEnableBanking
from sqlalchemy import select
from sqlalchemy.orm import Session
from sync_service import make_sync_service

from backend.models import Account, BalanceSnapshot, Scope, Transaction
from backend.models.bank_data import BankTransaction
from backend.services.bank_sync import BankSyncService

DAY = date(2026, 1, 15)
WITH_ID = BankTransaction("id-1", DAY, -5_00, "Card 12", "Corner Shop")
WITHOUT_ID = replace(WITH_ID, reference=None)


@pytest.fixture
def service(session: Session) -> BankSyncService:
    return make_sync_service(session, FakeEnableBanking())


@pytest.fixture
def account(session: Session) -> Account:
    account = make_account(scope=Scope.BUSINESS)
    save(session, account)
    return account


def count(session: Session) -> int:
    return len(session.scalars(select(Transaction)).all())


def test_new_transaction(service: BankSyncService, account: Account) -> None:
    (added,) = service.save_transactions(account, [WITH_ID])

    assert (added.booking_date, added.amount) == (DAY, -5_00)
    assert (added.description, added.counterparty) == ("Card 12", "Corner Shop")
    assert (added.scope, added.currency) == (Scope.BUSINESS, "EUR")
    assert not added.is_manual
    assert added.category_id is None


def test_second_run_adds_nothing(
    service: BankSyncService, account: Account, session: Session
) -> None:
    items = [WITH_ID, WITHOUT_ID, replace(WITHOUT_ID, amount=5_00)]

    assert len(service.save_transactions(account, items)) == 3
    assert service.save_transactions(account, items) == []
    # The days of the next sync only overlap in part.
    assert service.save_transactions(account, items[1:]) == []
    assert count(session) == 3


def test_identical_purchases_are_both_kept(
    service: BankSyncService, account: Account, session: Session
) -> None:
    assert len(service.save_transactions(account, [WITHOUT_ID, WITHOUT_ID])) == 2
    assert service.save_transactions(account, [WITHOUT_ID, WITHOUT_ID]) == []
    # A third one arrives later that day.
    assert len(service.save_transactions(account, [WITHOUT_ID] * 3)) == 1
    assert count(session) == 3


def test_payment_and_fee_with_one_id(
    service: BankSyncService, account: Account
) -> None:
    fee = replace(WITH_ID, amount=-10, description="Fee")

    assert len(service.save_transactions(account, [WITH_ID, fee])) == 2
    assert service.save_transactions(account, [fee]) == []
    assert service.save_transactions(account, [WITH_ID]) == []


def test_standing_order_keeps_its_id_every_month(
    service: BankSyncService, account: Account, session: Session
) -> None:
    next_month = replace(WITH_ID, booking_date=date(2026, 2, 15))

    assert len(service.save_transactions(account, [WITH_ID])) == 1
    assert len(service.save_transactions(account, [next_month])) == 1
    assert service.save_transactions(account, [next_month, WITH_ID]) == []
    days = session.scalars(select(Transaction.booking_date))
    assert set(days) == {DAY, date(2026, 2, 15)}


def test_identical_payments_with_one_id_are_both_kept(
    service: BankSyncService, account: Account, session: Session
) -> None:
    assert len(service.save_transactions(account, [WITH_ID, WITH_ID])) == 2
    assert service.save_transactions(account, [WITH_ID, WITH_ID]) == []
    assert count(session) == 2


def test_accounts_can_have_the_same_ids(
    service: BankSyncService, account: Account, session: Session
) -> None:
    other = make_account("Two")
    save(session, other)

    assert len(service.save_transactions(account, [WITH_ID])) == 1
    assert len(service.save_transactions(other, [WITH_ID])) == 1


def test_update_keeps_the_choices_made_by_hand(
    service: BankSyncService, account: Account, session: Session
) -> None:
    (item,) = service.save_transactions(account, [WITH_ID])
    food = make_expense_category("Food")
    save(session, food)
    item.category_id, item.scope, item.note = food.id, Scope.PRIVATE, "Mine"
    item.is_transfer = True
    item.hand_set_fields = ["category_id", "is_transfer", "note", "scope"]
    session.commit()

    service.save_transactions(account, [replace(WITH_ID, description="Card 12 GR")])
    session.commit()

    assert item.description == "Card 12 GR"
    assert (item.category_id, item.scope, item.note) == (
        food.id,
        Scope.PRIVATE,
        "Mine",
    )
    assert item.is_transfer
    assert len(item.hand_set_fields) == 4


def test_one_balance_for_each_day(
    service: BankSyncService, account: Account, session: Session
) -> None:
    tomorrow = date(2026, 1, 16)

    for amount, day in ((1_00, DAY), (2_00, DAY), (-3_00, tomorrow)):
        service.save_balance(account, amount, day)

    snapshots = session.scalars(select(BalanceSnapshot))
    assert {item.date: item.amount for item in snapshots} == {
        DAY: 2_00,
        tomorrow: -3_00,
    }


def test_withdrawal_is_a_transfer(service: BankSyncService, account: Account) -> None:
    item = replace(WITH_ID, is_withdrawal=True)

    (added,) = service.save_transactions(account, [item])
    assert added.is_transfer
    assert added.is_cash
    # So the user can still change it, and the next sync keeps that.
    assert added.hand_set_fields == []
    added.is_transfer = added.is_cash = False
    service.save_transactions(account, [item])
    assert not added.is_transfer
