"""Syncs the banks: `python -m backend.commands.sync_banks`. It runs every day."""

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from backend.core.config import ConfigurationError, load_job_settings
from backend.core.db import create_db_engine
from backend.exceptions import BankNotConfiguredError, ServiceError
from backend.models.bank_schemas import AccountSync
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.bank_session import BankSessionRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.setting import SettingRepository
from backend.repositories.sync_lock import SyncLock
from backend.repositories.transaction import TransactionRepository
from backend.services.bank_sync import BankSyncService
from backend.services.enable_banking import EnableBankingClient, create_bank_client
from backend.services.metrics.months import TIME_ZONE
from backend.services.rule import RuleService
from backend.services.settings import SettingsService
from backend.services.transfer import TransferService


def main() -> None:
    """Sync every linked account. The exit code is not 0 if one failed."""
    try:
        settings = load_job_settings()
        client = create_bank_client(settings)
        if client is None:
            raise BankNotConfiguredError
        engine = create_db_engine(settings)
        with Session(engine) as session:
            results = sync(session, engine, client, datetime.now(UTC))
    except (ConfigurationError, ServiceError) as error:
        raise SystemExit(str(error)) from None
    report(results)


def sync(
    session: Session, engine: Engine, client: EnableBankingClient, now: datetime
) -> list[AccountSync]:
    """Sync every linked account, and return what happened to each one."""
    transactions = TransactionRepository(session)
    service = BankSyncService(
        session,
        client,
        SyncLock(engine),
        SettingsService(session, SettingRepository(session)),
        AccountRepository(session),
        BankSessionRepository(session),
        transactions,
        BalanceSnapshotRepository(session),
        RuleService(
            session, RuleRepository(session), CategoryRepository(session), transactions
        ),
        TransferService(session, transactions),
    )
    return service.sync_all(now.astimezone(TIME_ZONE).date(), now)


def report(results: Sequence[AccountSync]) -> None:
    """Print the numbers only, because the log of the hosting is not private.

    Raises:
        SystemExit: If an account failed, so the hosting shows a failed run.
    """
    failed = sum(item.error is not None for item in results)
    added = sum(item.added for item in results)
    print(f"Accounts: {len(results)}. New transactions: {added}. Failed: {failed}.")
    if failed:
        raise SystemExit("The Balances screen says why an account failed.")


if __name__ == "__main__":
    main()
