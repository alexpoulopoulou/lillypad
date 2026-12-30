"""Builds the sync service for the tests."""

from fake_bank import PRIVATE_KEY, FakeEnableBanking
from sqlalchemy.orm import Session

from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.bank_session import BankSessionRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.setting import SettingRepository
from backend.repositories.sync_lock import SyncLock
from backend.repositories.transaction import TransactionRepository
from backend.services.bank_sync import BankSyncService
from backend.services.enable_banking import EnableBankingClient
from backend.services.rule import RuleService
from backend.services.settings import SettingsService
from backend.services.transfer import TransferService


def make_sync_service(session: Session, bank: FakeEnableBanking) -> BankSyncService:
    engine = session.connection().engine
    return BankSyncService(
        session,
        EnableBankingClient("test-app", PRIVATE_KEY, "", bank),
        SyncLock(engine),
        SettingsService(session, SettingRepository(session)),
        AccountRepository(session),
        BankSessionRepository(session),
        TransactionRepository(session),
        BalanceSnapshotRepository(session),
        RuleService(
            session,
            RuleRepository(session),
            CategoryRepository(session),
            TransactionRepository(session),
        ),
        TransferService(session, TransactionRepository(session)),
    )
