"""Deletes the transactions and the accounts, to start again."""

from datetime import datetime

from sqlalchemy.orm import Session

from backend.exceptions import SyncRunningError
from backend.models.data_schemas import ClearedData
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.bank_link import BankLinkRepository
from backend.repositories.bank_session import BankSessionRepository
from backend.repositories.invoice_vat import InvoiceVatRepository
from backend.repositories.sync_lock import SyncLock
from backend.repositories.transaction import TransactionRepository
from backend.services.bank_access import end_consents, find_open_consents
from backend.services.enable_banking import EnableBankingClient


class DataService:
    """Deletes the transactions and the accounts, to start again."""

    def __init__(
        self,
        session: Session,
        client: EnableBankingClient | None,
        lock: SyncLock,
        vat: InvoiceVatRepository,
        transactions: TransactionRepository,
        snapshots: BalanceSnapshotRepository,
        accounts: AccountRepository,
        sessions: BankSessionRepository,
        links: BankLinkRepository,
    ) -> None:
        self.session = session
        self.client = client
        self.lock = lock
        self.sessions = sessions
        # A table comes before the ones that it refers to.
        self.repositories = (vat, transactions, snapshots, accounts, sessions, links)

    def clear(self, now: datetime) -> ClearedData:
        """Delete every transaction and account, and end the access to the banks.

        The categories, budgets, rules and settings stay.

        Raises:
            SyncRunningError: If a sync is running, which would add some again.
        """
        with self.lock.hold() as is_mine:
            if not is_mine:
                raise SyncRunningError
            consents = find_open_consents(self.sessions.list_all(), now)
            for repository in self.repositories:
                repository.delete_all()
            self.session.commit()
        # Only now, so a bank that doesn't answer can't keep the data here.
        return ClearedData(open_banks=end_consents(self.client, consents))
