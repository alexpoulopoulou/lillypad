"""Copies the data of the banks to the database."""

import json
from collections import Counter
from collections.abc import Iterable
from datetime import date
from hashlib import sha256

from backend.models import Account, BalanceSnapshot, Transaction
from backend.models.bank_data import BankTransaction
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.transaction import TransactionRepository


class BankSyncService:
    """Copies the data of the banks to the database."""

    def __init__(
        self,
        transactions: TransactionRepository,
        snapshots: BalanceSnapshotRepository,
    ) -> None:
        self.transactions = transactions
        self.snapshots = snapshots

    def save_transactions(
        self, account: Account, items: Iterable[BankTransaction]
    ) -> list[Transaction]:
        """Add the new transactions, and update the ones that are there.

        An update only changes what the bank gives, so every choice made by hand
        or by a rule stays. This doesn't commit, because it is one step of a sync.

        Returns:
            The transactions that were added.
        """
        by_key = _add_keys(items)
        existing = self.transactions.get_by_bank_ids(account.id, by_key.keys())
        added = []
        for key, item in by_key.items():
            transaction = existing.get(key)
            if transaction is None:
                transaction = Transaction(
                    account_id=account.id, bank_transaction_id=key, amount=item.amount
                )
                added.append(transaction)
            transaction.booking_date = item.booking_date
            transaction.description = item.description
            transaction.counterparty = item.counterparty
            self.transactions.add(transaction)
        self.transactions.flush()
        return added

    def save_balance(self, account: Account, amount: int, today: date) -> None:
        """Save the balance of today, in place of an earlier one of today.

        This doesn't commit, because it is one step of a sync.
        """
        snapshot = self.snapshots.get_of_day(account.id, today)
        if snapshot is None:
            snapshot = BalanceSnapshot(account_id=account.id, date=today)
        snapshot.amount = amount
        self.snapshots.save(snapshot)


def _add_keys(items: Iterable[BankTransaction]) -> dict[str, BankTransaction]:
    """Give each transaction a key that is the same in every sync.

    The key has the ID of the bank and the amount, because some banks use one ID
    for two transactions, such as a payment and its fee. Without an ID, it is a
    hash with a counter, so two identical purchases on one day are both kept.
    """
    counts: Counter[str] = Counter()
    by_key = {}
    for item in items:
        if item.reference is not None:
            key = f"{item.reference}:{item.amount}"
        else:
            values = [str(item.booking_date), item.amount, item.description]
            digest = sha256(json.dumps(values).encode()).hexdigest()
            counts[digest] += 1
            key = f"{digest}:{counts[digest]}"
        by_key[key] = item
    return by_key
