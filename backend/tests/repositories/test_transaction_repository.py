from datetime import date
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import Account, Category, CategoryType, Scope, Transaction
from backend.repositories.account import AccountRepository
from backend.repositories.transaction import TransactionRepository


@pytest.fixture
def repository(session: Session) -> TransactionRepository:
    return TransactionRepository(session)


@pytest.fixture
def account(session: Session) -> Account:
    account = Account(name="Work", bank="Test Bank", scope=Scope.BUSINESS)
    return AccountRepository(session).save(account)


def make(**values: Any) -> Transaction:
    defaults = {"booking_date": date(2026, 1, 15), "amount": -12_34}
    return Transaction(**(defaults | values))


def test_scope_comes_from_the_account(
    repository: TransactionRepository, account: Account
) -> None:
    saved = repository.save(make(account_id=account.id, bank_transaction_id="1"))

    assert saved.scope is Scope.BUSINESS


def test_given_scope_is_kept(
    repository: TransactionRepository, account: Account
) -> None:
    saved = repository.save(
        make(account_id=account.id, bank_transaction_id="1", scope=Scope.PRIVATE)
    )

    assert saved.scope is Scope.PRIVATE


def test_bank_id_is_unique_per_account(
    repository: TransactionRepository, account: Account, session: Session
) -> None:
    other = Account(name="Home", bank="Test Bank", scope=Scope.PRIVATE)
    AccountRepository(session).save(other)
    repository.save(make(account_id=account.id, bank_transaction_id="1"))
    repository.save(make(account_id=other.id, bank_transaction_id="1"))

    with pytest.raises(IntegrityError, match="uq_transaction_account_id"):
        repository.save(make(account_id=account.id, bank_transaction_id="1"))


def test_manual_entry_needs_no_account(repository: TransactionRepository) -> None:
    cash = repository.save(make(is_manual=True, scope=Scope.PRIVATE))

    assert cash.account_id is None
    assert cash.currency == "EUR"


def test_two_transfers_can_be_paired(
    repository: TransactionRepository, account: Account
) -> None:
    ids = {"account_id": account.id, "is_transfer": True}
    sent = repository.save(make(bank_transaction_id="1", **ids))
    received = repository.save(make(bank_transaction_id="2", amount=12_34, **ids))

    sent.transfer_pair_id = received.id
    received.transfer_pair_id = sent.id
    repository.flush()


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"bank_transaction_id": "1"}, "bank_entry_has_ids"),
        (
            {"is_manual": True, "bank_transaction_id": "1"},
            "manual_entry_has_no_bank_id",
        ),
    ],
)
def test_wrong_combination_is_refused(
    repository: TransactionRepository, values: dict[str, Any], constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=f"ck_transaction_{constraint}"):
        repository.save(make(scope=Scope.PRIVATE, **values))


def test_only_a_transfer_can_have_a_pair(repository: TransactionRepository) -> None:
    first = repository.save(make(is_manual=True, scope=Scope.PRIVATE))
    second = make(is_manual=True, scope=Scope.PRIVATE, transfer_pair_id=first.id)

    with pytest.raises(IntegrityError, match="only_transfers_have_a_pair"):
        repository.save(second)


def test_transactions_of_a_period_come_with_their_categories(
    repository: TransactionRepository, session: Session
) -> None:
    category = Category(name="Food", type=CategoryType.VARIABLE, monthly_budget=0)
    session.add(category)
    session.flush()
    for day in (11, 9, 10, 12):
        repository.save(
            make(
                booking_date=date(2026, 1, day),
                category_id=category.id,
                is_manual=True,
                scope=Scope.PRIVATE,
            )
        )
    session.expunge_all()

    found = repository.list_between(date(2026, 1, 10), date(2026, 1, 11))

    assert [item.booking_date.day for item in found] == [10, 11]
    assert [item.category.name for item in found if item.category] == ["Food"] * 2
