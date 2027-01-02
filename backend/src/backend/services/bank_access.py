"""Ends the access of the app to a bank."""

import logging
from collections.abc import Iterable
from datetime import datetime

from sqlalchemy.orm import Session

from backend.exceptions import (
    BankConnectionError,
    BankConsentEndedError,
    SyncRunningError,
    ValidationError,
)
from backend.models import BankSession, BankSessionStatus
from backend.models.bank_schemas import DisconnectedBank
from backend.repositories.account import AccountRepository
from backend.repositories.bank_session import BankSessionRepository
from backend.repositories.sync_lock import SyncLock
from backend.services.enable_banking import EnableBankingClient

logger = logging.getLogger(__name__)


class BankAccessService:
    """Ends the access of the app to a bank."""

    def __init__(
        self,
        session: Session,
        client: EnableBankingClient | None,
        lock: SyncLock,
        accounts: AccountRepository,
        sessions: BankSessionRepository,
    ) -> None:
        self.session = session
        self.client = client
        self.lock = lock
        self.accounts = accounts
        self.sessions = sessions

    def disconnect(self, bank: str, now: datetime) -> DisconnectedBank:
        """Stop reading a bank, and end the access that the user gave.

        Its accounts keep their transactions and their last balance. Linking the
        bank again continues from there.

        Raises:
            ValidationError: If no account of the bank is linked.
            SyncRunningError: If a sync is running, which may be reading it.
        """
        with self.lock.hold() as is_mine:
            if not is_mine:
                raise SyncRunningError
            accounts = [
                item
                for item in self.accounts.list_all()
                if item.bank == bank and item.bank_session_id is not None
            ]
            if not accounts:
                raise ValidationError("This bank is not linked.")
            for account in accounts:
                account.bank_account_id = None
                account.bank_session_id = None
                account.last_sync_error = None
            self.accounts.flush()
            # Also the older ones, which a newer link replaced.
            sessions = [item for item in self.sessions.list_all() if item.bank == bank]
            consents = find_open_consents(sessions, now)
            for item in sessions:
                self.sessions.delete(item)
            self.session.commit()
        # Only now, so a bank that doesn't answer can't keep the app reading it.
        return DisconnectedBank(is_open=bool(end_consents(self.client, consents)))


def find_open_consents(
    sessions: Iterable[BankSession], now: datetime
) -> list[tuple[str, str]]:
    """Return the session ID and the bank of each consent that may still work."""
    return [
        (item.provider_session_id, item.bank)
        for item in sessions
        if item.valid_until > now and item.status != BankSessionStatus.EXPIRED
    ]


def end_consents(
    client: EnableBankingClient | None, consents: Iterable[tuple[str, str]]
) -> list[str]:
    """End the consents, and return the banks where that failed."""
    open_banks = set()
    for session_id, bank in consents:
        try:
            if client is None:
                open_banks.add(bank)
            else:
                client.close_session(session_id)
        except BankConsentEndedError:
            pass
        except BankConnectionError as error:
            logger.warning("The access to a bank stays open: %s", error.message)
            open_banks.add(bank)
    return sorted(open_banks)
