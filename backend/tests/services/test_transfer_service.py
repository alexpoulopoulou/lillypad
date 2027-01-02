from datetime import date

import pytest
from factories import (
    make_account,
    make_bank_transaction,
    make_expense_category,
    make_transaction,
    save,
)
from sqlalchemy.orm import Session

from backend.models import Account, Transaction
from backend.repositories.transaction import TransactionRepository
from backend.services.transfer import TransferService


@pytest.fixture
def service(session: Session) -> TransferService:
    return TransferService(session, TransactionRepository(session))


@pytest.fixture
def one(session: Session) -> Account:
    account = make_account("One")
    save(session, account)
    return account


@pytest.fixture
def two(session: Session) -> Account:
    account = make_account("Two")
    save(session, account)
    return account


def add(session: Session, account: Account, amount: int, day: int) -> Transaction:
    item = make_bank_transaction(account, amount, day=date(2026, 1, day))
    save(session, item)
    return item


def is_pair(sent: Transaction, received: Transaction) -> bool:
    return (
        sent.is_transfer
        and received.is_transfer
        and sent.transfer_pair_id == received.id
        and received.transfer_pair_id == sent.id
    )


def is_untouched(item: Transaction) -> bool:
    return not item.is_transfer and item.transfer_pair_id is None


@pytest.mark.parametrize(
    ("day", "is_found"), [(6, False), (7, True), (10, True), (13, True), (14, False)]
)
def test_date_limit(
    service: TransferService,
    session: Session,
    one: Account,
    two: Account,
    day: int,
    is_found: bool,
) -> None:
    sent, received = add(session, one, -50_00, 10), add(session, two, 50_00, day)

    assert service.detect() == int(is_found)
    # The service committed, so this undoes nothing.
    session.rollback()

    assert is_pair(sent, received) is is_found
    assert is_untouched(sent) is not is_found
    # What was detected is not a choice by hand.
    assert sent.hand_set_fields == []


def test_these_are_not_transfers(
    service: TransferService, session: Session, one: Account, two: Account
) -> None:
    add(session, one, -50_00, 10)
    add(session, one, 50_00, 10)
    add(session, two, 50_01, 10)
    add(session, one, 0, 10)
    add(session, two, 0, 10)
    # Cash is in no account.
    save(session, make_transaction(50_00, day=date(2026, 1, 10)))

    assert service.detect() == 0


def test_other_currency_is_not_a_transfer(
    service: TransferService, session: Session, one: Account, two: Account
) -> None:
    sent, foreign = add(session, one, -50_00, 10), add(session, two, 50_00, 10)
    foreign.currency = "USD"
    save(session, foreign)

    assert service.detect() == 0
    assert is_untouched(sent)


def test_closest_date_is_paired_first(
    service: TransferService, session: Session, one: Account, two: Account
) -> None:
    early, late = add(session, one, -50_00, 10), add(session, one, -50_00, 12)
    received = add(session, two, 50_00, 13)

    assert service.detect() == 1

    assert is_pair(late, received)
    assert is_untouched(early)


def test_each_transaction_is_in_one_pair(
    service: TransferService, session: Session, one: Account, two: Account
) -> None:
    sent = [add(session, one, -50_00, day) for day in (10, 11)]
    received = [add(session, two, 50_00, day) for day in (10, 11)]

    assert service.detect() == 2
    assert is_pair(sent[0], received[0])
    assert is_pair(sent[1], received[1])

    # A second run finds nothing new, and changes nothing.
    assert service.detect() == 0
    assert is_pair(sent[0], received[0])


def test_flag_set_by_hand_stays(
    service: TransferService, session: Session, one: Account, two: Account
) -> None:
    sent, received = add(session, one, -50_00, 10), add(session, two, 50_00, 10)
    sent.hand_set_fields = ["is_transfer"]
    save(session, sent)

    assert service.detect() == 0
    assert is_untouched(received)

    # Marked as a transfer by hand, so only the other side was missing.
    sent.is_transfer = True
    save(session, sent)
    assert service.detect() == 1
    assert is_pair(sent, received)
    assert sent.hand_set_fields == ["is_transfer"]


def test_category_chosen_by_hand_is_not_a_transfer(
    service: TransferService, session: Session, one: Account, two: Account
) -> None:
    sent, received = add(session, one, -50_00, 10), add(session, two, 50_00, 10)
    sent.category = make_expense_category()
    sent.hand_set_fields = ["category_id"]
    save(session, sent)
    assert service.detect() == 0

    # A category from a rule doesn't stop it.
    sent.hand_set_fields = []
    save(session, sent)
    assert service.detect() == 1
    assert is_pair(sent, received)


def test_tax_payment_is_not_a_transfer(
    service: TransferService, session: Session, one: Account, two: Account
) -> None:
    sent, _ = add(session, one, -50_00, 10), add(session, two, 50_00, 10)
    sent.is_tax_payment = True
    save(session, sent)

    assert service.detect() == 0


def test_withdrawal_is_not_paired(
    service: TransferService, session: Session, one: Account, two: Account
) -> None:
    withdrawal = add(session, one, -50_00, 10)
    withdrawal.is_transfer = withdrawal.is_cash = True
    save(session, withdrawal)
    # Somebody paid the same amount to another account on that day.
    received = add(session, two, 50_00, 10)

    assert service.detect() == 0
    assert withdrawal.is_transfer
    assert is_untouched(received)
