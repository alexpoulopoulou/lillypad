from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import Account, BalanceSnapshot, Scope
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository


def test_one_balance_per_account_and_day(session: Session) -> None:
    accounts = AccountRepository(session)
    snapshots = BalanceSnapshotRepository(session)
    one = accounts.save(Account(name="One", bank="Test Bank", scope=Scope.PRIVATE))
    two = accounts.save(Account(name="Two", bank="Test Bank", scope=Scope.PRIVATE))
    day, next_day = date(2026, 1, 15), date(2026, 1, 16)

    # More than 32 bits can hold, and below zero.
    snapshots.save(BalanceSnapshot(account_id=one.id, date=day, amount=3_000_000_000))
    snapshots.save(BalanceSnapshot(account_id=one.id, date=next_day, amount=-1))
    snapshots.save(BalanceSnapshot(account_id=two.id, date=day, amount=1))

    with pytest.raises(IntegrityError, match="uq_balance_snapshot_account_id_date"):
        snapshots.save(BalanceSnapshot(account_id=one.id, date=day, amount=2))


def test_latest_snapshot_of_each_account(session: Session) -> None:
    accounts = AccountRepository(session)
    snapshots = BalanceSnapshotRepository(session)
    one = accounts.save(Account(name="One", bank="Test Bank", scope=Scope.PRIVATE))
    two = accounts.save(Account(name="Two", bank="Test Bank", scope=Scope.PRIVATE))
    for account, day in [(one, 10), (one, 12), (one, 14), (two, 11), (two, 14)]:
        snapshots.save(
            BalanceSnapshot(account_id=account.id, date=date(2026, 1, day), amount=day)
        )

    latest = snapshots.list_latest(date(2026, 1, 13))

    assert {item.account_id: item.amount for item in latest} == {one.id: 12, two.id: 11}
    assert snapshots.list_latest(date(2026, 1, 9)) == []

    since = snapshots.list_since(date(2026, 1, 13))
    assert sorted(item.amount for item in since) == [11, 12, 14, 14]
