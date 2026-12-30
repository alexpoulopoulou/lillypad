from collections.abc import Sequence
from datetime import date, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.exceptions import ConflictError
from backend.models import (
    Account,
    BalanceSnapshot,
    Category,
    CategoryType,
    Scope,
    Transaction,
)
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.demo_data import DemoDataService

TODAY = date(2026, 3, 20)


@pytest.fixture
def service(session: Session) -> DemoDataService:
    return DemoDataService(
        session,
        AccountRepository(session),
        CategoryRepository(session),
        TransactionRepository(session),
        BalanceSnapshotRepository(session),
    )


def all_transactions(session: Session) -> Sequence[Transaction]:
    return session.scalars(select(Transaction)).all()


def test_data_covers_12_months_and_every_kind(
    service: DemoDataService, session: Session
) -> None:
    number = service.create(TODAY)
    # The service committed, so this undoes nothing.
    session.rollback()

    transactions = all_transactions(session)
    assert len(transactions) == number
    months = {(t.booking_date.year, t.booking_date.month) for t in transactions}
    assert len(months) == 12
    assert min(months) == (2025, 4)
    assert max(t.booking_date for t in transactions) <= TODAY

    income = {
        category.id
        for category in session.scalars(select(Category))
        if category.type is CategoryType.INCOME
    }
    regular = [t for t in transactions if not t.is_transfer and not t.is_tax_payment]
    assert any(t.is_tax_payment for t in transactions)
    assert any(t.is_manual and t.account_id is None for t in transactions)
    assert any(t.amount > 0 and t.category_id in income for t in regular)
    # A refund is money that comes back in an expense category.
    assert any(t.amount > 0 and t.category_id not in {*income, None} for t in regular)
    assert any(t.amount > 0 and t.category_id is None for t in regular)
    assert any(t.amount < 0 and t.category_id is None for t in regular)
    assert {t.scope for t in transactions} == set(Scope)


def test_transfers_are_paired(service: DemoDataService, session: Session) -> None:
    service.create(TODAY)

    transfers = {t.id: t for t in all_transactions(session) if t.is_transfer}
    assert len(transfers) == 24
    for transfer in transfers.values():
        assert transfer.transfer_pair_id is not None
        pair = transfers[transfer.transfer_pair_id]
        assert pair.transfer_pair_id == transfer.id
        assert pair.amount == -transfer.amount
        assert pair.account_id != transfer.account_id


def test_balances_match_the_transactions(
    service: DemoDataService, session: Session
) -> None:
    service.create(TODAY)

    for account in session.scalars(select(Account)):
        balances = {
            snapshot.date: snapshot.amount
            for snapshot in session.scalars(
                select(BalanceSnapshot).where(BalanceSnapshot.account_id == account.id)
            )
        }
        first, last = min(balances), max(balances)
        assert (first, last) == (date(2025, 4, 1), TODAY)
        assert len(balances) == (last - first + timedelta(days=1)).days
        moved = session.scalar(
            select(func.sum(Transaction.amount)).where(
                Transaction.account_id == account.id, Transaction.booking_date > first
            )
        )
        assert balances[last] - balances[first] == moved


@pytest.mark.parametrize("day", [1, 31])
def test_every_day_of_a_month_works(service: DemoDataService, day: int) -> None:
    assert service.create(date(2026, 1, day)) > 0


def test_database_with_data_is_refused(
    service: DemoDataService, session: Session
) -> None:
    account = Account(name="Real", bank="Real Bank", scope=Scope.PRIVATE)
    AccountRepository(session).save(account)

    with pytest.raises(ConflictError, match="not empty"):
        service.create(TODAY)

    assert all_transactions(session) == []


def test_second_run_is_refused(service: DemoDataService) -> None:
    service.create(TODAY)

    with pytest.raises(ConflictError, match="not empty"):
        service.create(TODAY)
