"""Dependencies of the routes."""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Query, Request
from fastgate import User, current_user
from sqlalchemy.orm import Session

from backend.api.errors import ErrorStatuses
from backend.core.config import Settings
from backend.exceptions import (
    AccountNotAllowedError,
    BankNotConfiguredError,
    ValidationError,
)
from backend.models.fields import AppDate
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.bank_link import BankLinkRepository
from backend.repositories.bank_session import BankSessionRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.category_group import CategoryGroupRepository
from backend.repositories.invoice_vat import InvoiceVatRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.setting import SettingRepository
from backend.repositories.sync_lock import SyncLock
from backend.repositories.transaction import TransactionRepository
from backend.services.account import AccountService
from backend.services.balance import BalanceService
from backend.services.bank_access import BankAccessService
from backend.services.bank_connection import BankConnectionService
from backend.services.bank_sync import BankSyncService
from backend.services.category import CategoryService
from backend.services.category_group import CategoryGroupService
from backend.services.data import DataService
from backend.services.enable_banking import EnableBankingClient
from backend.services.export import ExportService
from backend.services.google_drive import GoogleDriveClient
from backend.services.insights import InsightsService
from backend.services.metrics.months import get_today
from backend.services.metrics.periods import Period, PeriodPreset
from backend.services.overview import OverviewService
from backend.services.rule import RuleService
from backend.services.settings import SettingsService
from backend.services.sheet import SheetService
from backend.services.transaction import TransactionService
from backend.services.transfer import TransferService
from backend.services.vat import VatService

# A value that breaks a rule gets the same status as one of the wrong type.
error_statuses: ErrorStatuses = {AccountNotAllowedError: 403, ValidationError: 422}


def get_settings(request: Request) -> Settings:
    """Return the configuration of the app."""
    settings = request.app.state.settings
    assert isinstance(settings, Settings)
    return settings


SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_session(request: Request) -> Iterator[Session]:
    """Give a database session, and close it after the request.

    It never commits by itself, because only services commit. Closing it undoes
    everything that is not committed.
    """
    with Session(request.app.state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def get_allowed_user(
    user: Annotated[User, Depends(current_user)], settings: SettingsDep
) -> User:
    """Return the signed-in user, if it is the one who can use the app.

    fastgate lets every Google account sign in, so this check decides access.

    Raises:
        AccountNotAllowedError: If it is another account, or Google did not
            verify the email address.
    """
    is_allowed = (
        user.email_verified is True
        and user.email is not None
        and user.email.casefold() == settings.allowed_email.casefold()
    )
    if not is_allowed:
        raise AccountNotAllowedError
    return user


AllowedUserDep = Annotated[User, Depends(get_allowed_user)]


def require_same_origin(request: Request) -> None:
    """Refuse a change that a page of another site sent.

    The session cookie is `SameSite=Lax`, so a browser still sends it with a
    form on another subdomain. A browser sets this header itself, and a page
    can't change it. A client that is not a browser doesn't send it.

    Raises:
        HTTPException: With the status 403 if the request came from another site.
    """
    is_change = request.method not in ("GET", "HEAD", "OPTIONS")
    site = request.headers.get("Sec-Fetch-Site", "same-origin")
    if is_change and site not in ("same-origin", "none"):
        raise HTTPException(403, "The request came from another site.")


TodayDep = Annotated[date, Depends(get_today)]


def get_now() -> datetime:
    """Return the current time."""
    return datetime.now(UTC)


NowDep = Annotated[datetime, Depends(get_now)]


def get_settings_service(session: SessionDep) -> SettingsService:
    """Build the service of the settings."""
    return SettingsService(session, SettingRepository(session))


SettingsServiceDep = Annotated[SettingsService, Depends(get_settings_service)]


def get_period(
    settings: SettingsServiceDep,
    today: TodayDep,
    preset: Annotated[PeriodPreset | None, Query(alias="period")] = None,
    first_day: Annotated[AppDate | None, Query(alias="from")] = None,
    last_day: Annotated[AppDate | None, Query(alias="to")] = None,
) -> Period:
    """Read a period: a preset, or the first and the last day.

    Without any parameter, it is the current month.

    Raises:
        ValidationError: If the parameters don't belong together, or the period
            ends before it starts.
    """
    if first_day is None and last_day is None:
        start_day = settings.get().month_start_day
        return Period.of_preset(preset or PeriodPreset.THIS_MONTH, today, start_day)
    if preset is not None:
        raise ValidationError("Give a period or dates, and not both.")
    if first_day is None or last_day is None:
        raise ValidationError("Give both the first and the last day.")
    return Period(first_day, last_day)


PeriodDep = Annotated[Period, Depends(get_period)]


def get_overview_service(
    session: SessionDep, settings: SettingsServiceDep
) -> OverviewService:
    """Build the service of the Overview."""
    return OverviewService(
        settings,
        TransactionRepository(session),
        CategoryRepository(session),
    )


OverviewServiceDep = Annotated[OverviewService, Depends(get_overview_service)]


def get_insights_service(
    session: SessionDep, settings: SettingsServiceDep
) -> InsightsService:
    """Build the service of Insights."""
    return InsightsService(
        settings, TransactionRepository(session), BalanceSnapshotRepository(session)
    )


InsightsServiceDep = Annotated[InsightsService, Depends(get_insights_service)]


def get_balance_service(
    session: SessionDep, settings: SettingsServiceDep
) -> BalanceService:
    """Build the service of Balances."""
    return BalanceService(
        settings,
        AccountRepository(session),
        BalanceSnapshotRepository(session),
        TransactionRepository(session),
        BankSessionRepository(session),
    )


BalanceServiceDep = Annotated[BalanceService, Depends(get_balance_service)]


def get_vat_service(session: SessionDep) -> VatService:
    """Build the service of the VAT of invoices."""
    return VatService(
        InvoiceVatRepository(session),
        TransactionRepository(session),
        CategoryRepository(session),
        CategoryGroupRepository(session),
    )


VatServiceDep = Annotated[VatService, Depends(get_vat_service)]


def get_transaction_service(
    session: SessionDep, vat: VatServiceDep
) -> TransactionService:
    """Build the service of the transactions."""
    return TransactionService(
        session,
        TransactionRepository(session),
        CategoryRepository(session),
        AccountRepository(session),
        vat,
    )


TransactionServiceDep = Annotated[TransactionService, Depends(get_transaction_service)]


def get_export_service(session: SessionDep) -> ExportService:
    """Build the service that exports the transactions."""
    return ExportService(TransactionRepository(session), AccountRepository(session))


ExportServiceDep = Annotated[ExportService, Depends(get_export_service)]


def get_sheet_service(request: Request, export: ExportServiceDep) -> SheetService:
    """Build the service that saves the transactions as a Google Sheet."""
    client = request.app.state.drive_client
    assert isinstance(client, GoogleDriveClient)
    return SheetService(export, client)


SheetServiceDep = Annotated[SheetService, Depends(get_sheet_service)]


def get_category_service(
    session: SessionDep, settings: SettingsServiceDep
) -> CategoryService:
    """Build the service of the categories."""
    return CategoryService(
        session,
        CategoryRepository(session),
        CategoryGroupRepository(session),
        TransactionRepository(session),
        RuleRepository(session),
        InvoiceVatRepository(session),
        settings,
    )


CategoryServiceDep = Annotated[CategoryService, Depends(get_category_service)]


def get_category_group_service(session: SessionDep) -> CategoryGroupService:
    """Build the service of the groups of categories."""
    return CategoryGroupService(
        session, CategoryGroupRepository(session), CategoryRepository(session)
    )


CategoryGroupServiceDep = Annotated[
    CategoryGroupService, Depends(get_category_group_service)
]


def get_rule_service(session: SessionDep) -> RuleService:
    """Build the service of the categorisation rules."""
    return RuleService(
        session,
        RuleRepository(session),
        CategoryRepository(session),
        TransactionRepository(session),
    )


RuleServiceDep = Annotated[RuleService, Depends(get_rule_service)]


def get_bank_client(request: Request) -> EnableBankingClient:
    """Return the client of Enable Banking.

    Raises:
        BankNotConfiguredError: If its settings are missing.
    """
    client = request.app.state.bank_client
    if client is None:
        raise BankNotConfiguredError
    assert isinstance(client, EnableBankingClient)
    return client


BankClientDep = Annotated[EnableBankingClient, Depends(get_bank_client)]


def get_bank_connection_service(
    session: SessionDep, client: BankClientDep
) -> BankConnectionService:
    """Build the service that links banks."""
    return BankConnectionService(
        session,
        client,
        BankLinkRepository(session),
        BankSessionRepository(session),
        AccountRepository(session),
    )


BankConnectionServiceDep = Annotated[
    BankConnectionService, Depends(get_bank_connection_service)
]


def get_bank_access_service(request: Request, session: SessionDep) -> BankAccessService:
    """Build the service that disconnects banks. It works without Enable Banking."""
    return BankAccessService(
        session,
        request.app.state.bank_client,
        SyncLock(request.app.state.engine),
        AccountRepository(session),
        BankSessionRepository(session),
    )


BankAccessServiceDep = Annotated[BankAccessService, Depends(get_bank_access_service)]


def get_account_service(session: SessionDep) -> AccountService:
    """Build the service of the accounts."""
    return AccountService(
        session, AccountRepository(session), TransactionRepository(session)
    )


AccountServiceDep = Annotated[AccountService, Depends(get_account_service)]


def get_bank_sync_service(
    request: Request,
    session: SessionDep,
    client: BankClientDep,
    settings: SettingsServiceDep,
    rules: RuleServiceDep,
) -> BankSyncService:
    """Build the service that syncs the banks."""
    transactions = TransactionRepository(session)
    return BankSyncService(
        session,
        client,
        SyncLock(request.app.state.engine),
        settings,
        AccountRepository(session),
        BankSessionRepository(session),
        transactions,
        BalanceSnapshotRepository(session),
        rules,
        TransferService(session, transactions),
    )


BankSyncServiceDep = Annotated[BankSyncService, Depends(get_bank_sync_service)]


def get_data_service(request: Request, session: SessionDep) -> DataService:
    """Build the service that deletes the data. It works without Enable Banking."""
    return DataService(
        session,
        request.app.state.bank_client,
        SyncLock(request.app.state.engine),
        InvoiceVatRepository(session),
        TransactionRepository(session),
        BalanceSnapshotRepository(session),
        AccountRepository(session),
        BankSessionRepository(session),
        BankLinkRepository(session),
    )


DataServiceDep = Annotated[DataService, Depends(get_data_service)]
