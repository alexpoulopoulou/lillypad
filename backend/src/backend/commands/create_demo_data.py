"""Creates demo data: `python -m backend.commands.create_demo_data`."""

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from backend.core.config import ConfigurationError, load_job_settings
from backend.core.db import create_db_engine
from backend.exceptions import ServiceError
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.demo_data import DemoDataService


def main() -> None:
    """Fill the empty database with demo data."""
    today = datetime.now(ZoneInfo("Europe/Athens")).date()
    try:
        with Session(create_db_engine(load_job_settings())) as session:
            service = DemoDataService(
                session,
                AccountRepository(session),
                CategoryRepository(session),
                TransactionRepository(session),
                BalanceSnapshotRepository(session),
            )
            number = service.create(today)
    except (ConfigurationError, ServiceError) as error:
        raise SystemExit(str(error)) from None
    print(f"Created {number} made-up transactions.")


if __name__ == "__main__":
    main()
