"""Builds the sync service for the tests."""

from fake_bank import PRIVATE_KEY, FakeEnableBanking
from sqlalchemy.orm import Session

from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.setting import SettingRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.bank_sync import BankSyncService
from backend.services.enable_banking import EnableBankingClient
from backend.services.settings import SettingsService


def make_sync_service(session: Session, bank: FakeEnableBanking) -> BankSyncService:
    return BankSyncService(
        session,
        EnableBankingClient("test-app", PRIVATE_KEY, "", bank),
        SettingsService(session, SettingRepository(session)),
        TransactionRepository(session),
        BalanceSnapshotRepository(session),
    )
