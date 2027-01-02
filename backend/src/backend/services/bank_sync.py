"""Copies the data of the banks to the database."""

import json
import logging
import traceback
from collections import Counter
from collections.abc import Iterable
from datetime import date, datetime, timedelta
from hashlib import sha256
from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import (
    BankConsentEndedError,
    ServiceError,
    SyncRunningError,
)
from backend.models import (
    Account,
    BalanceSnapshot,
    BankSession,
    BankSessionStatus,
    Transaction,
)
from backend.models.bank_data import BankTransaction
from backend.models.bank_schemas import AccountSync
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.bank_session import BankSessionRepository
from backend.repositories.sync_lock import SyncLock
from backend.repositories.transaction import TransactionRepository
from backend.services.enable_banking import EnableBankingClient
from backend.services.metrics.months import TIME_ZONE, Month
from backend.services.rule import RuleService
from backend.services.settings import SettingsService
from backend.services.transfer import TransferService

logger = logging.getLogger(__name__)

# A bank can book a transaction a few days late.
OVERLAP = timedelta(days=5)


class BankSyncService:
    """Copies the data of the banks to the database."""

    def __init__(
        self,
        session: Session,
        client: EnableBankingClient,
        lock: SyncLock,
        settings: SettingsService,
        accounts: AccountRepository,
        sessions: BankSessionRepository,
        transactions: TransactionRepository,
        snapshots: BalanceSnapshotRepository,
        rules: RuleService,
        transfers: TransferService,
    ) -> None:
        self.session = session
        self.client = client
        self.lock = lock
        self.settings = settings
        self.accounts = accounts
        self.sessions = sessions
        self.transactions = transactions
        self.snapshots = snapshots
        self.rules = rules
        self.transfers = transfers

    def sync_all(self, today: date, now: datetime) -> list[AccountSync]:
        """Sync every linked account, and sort the new transactions.

        An account that fails doesn't stop the others. The rules run first, and
        then transfers are detected across all accounts.

        Returns:
            What happened to each account.

        Raises:
            SyncRunningError: If another sync is running.
        """
        with self.lock.hold() as is_mine:
            if not is_mine:
                raise SyncRunningError
            results = []
            added: list[Transaction] = []
            for account in self.accounts.list_linked():
                result, items = self._try_account(account, today, now)
                results.append(result)
                added += items
            self.rules.apply_all(added)
            self.transfers.detect()
            return results

    def _try_account(
        self, account: Account, today: date, now: datetime
    ) -> tuple[AccountSync, list[Transaction]]:
        """Sync an account in its own transaction, and save the error if it fails."""
        added: list[Transaction] = []
        message: str | None = None
        bank_session = self._get_bank_session(account)
        try:
            if _is_ended(bank_session, now):
                raise BankConsentEndedError
            added = self.sync_account(account, today, now)
        except Exception as error:  # noqa: BLE001  A bug must not stop the others.
            self.session.rollback()
            message = _describe(error, account.id)
            if isinstance(error, BankConsentEndedError):
                bank_session.status = BankSessionStatus.EXPIRED
            account.last_sync_error = message
            self.session.commit()
        result = AccountSync(
            account_id=account.id, name=account.name, added=len(added), error=message
        )
        return result, added

    def _get_bank_session(self, account: Account) -> BankSession:
        assert account.bank_session_id is not None
        bank_session = self.sessions.get_by_id(account.bank_session_id)
        assert bank_session is not None
        return bank_session

    def sync_account(
        self, account: Account, today: date, now: datetime
    ) -> list[Transaction]:
        """Fetch what is new in a linked account, and save it in one commit.

        The first sync starts with the current month. A later one starts five
        days before the last sync.

        Returns:
            The transactions that were added.

        Raises:
            BankConnectionError: If the bank can't be read. Nothing is saved.
        """
        # Fetch everything first, so a failure leaves nothing half done.
        assert account.bank_account_id is not None
        bank_account_id = UUID(account.bank_account_id)
        first_day = self._get_first_day(account, today)
        items = self.client.get_transactions(bank_account_id, first_day, today)
        balance = self.client.get_balance(bank_account_id)

        added = self.save_transactions(account, items)
        self.save_balance(account, balance, today)
        account.last_synced_at = now
        account.last_sync_error = None
        self.session.commit()
        return added

    def _get_first_day(self, account: Account, today: date) -> date:
        if account.last_synced_at is None:
            start_day = self.settings.get().month_start_day
            return Month.containing(today, start_day).first_day
        return account.last_synced_at.astimezone(TIME_ZONE).date() - OVERLAP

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
                    account_id=account.id,
                    bank_transaction_id=key,
                    amount=item.amount,
                    # Cash still belongs to the user. It is spent later.
                    is_transfer=item.is_withdrawal,
                    is_cash=item.is_withdrawal,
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


def _is_ended(bank_session: BankSession, now: datetime) -> bool:
    return (
        bank_session.status is not BankSessionStatus.ACTIVE
        or bank_session.valid_until <= now
    )


def _describe(error: Exception, account_id: UUID) -> str:
    """Return what the user can see about an error, and log an unexpected one."""
    if isinstance(error, ServiceError):
        return error.message
    # The text of the error stays out of the log, because it can hold the data of
    # the bank. The lines of code are enough to find the mistake.
    logger.error(
        "The sync of account %s failed with %s:\n%s",
        account_id,
        type(error).__name__,
        "".join(traceback.format_tb(error.__traceback__)),
    )
    return "Something went wrong in the app. The log of the server says where."


def _add_keys(items: Iterable[BankTransaction]) -> dict[str, BankTransaction]:
    """Give each transaction a key that is the same in every sync.

    The ID of the bank is not enough: some banks use one ID for a payment and its
    fee, or for a standing order every month. So the key also has the day and the
    amount. Without an ID, it has the description. A counter keeps both of two
    identical payments on one day.
    """
    counts: Counter[str] = Counter()
    by_key = {}
    for item in items:
        if item.reference is not None:
            base = f"{item.reference}:{item.booking_date}:{item.amount}"
        else:
            values = [str(item.booking_date), item.amount, item.description]
            base = sha256(json.dumps(values).encode()).hexdigest()
        counts[base] += 1
        by_key[f"{base}:{counts[base]}"] = item
    return by_key
