"""Builds the Balances screen."""

from collections import defaultdict
from collections.abc import Sequence
from datetime import date, datetime, timedelta
from uuid import UUID

from backend.models import BankSession, BankSessionStatus, Transaction
from backend.models.balances import (
    AccountCard,
    BalanceMonth,
    BalancesOverview,
    ConsentInfo,
    ConsentStatus,
    PaymentInfo,
    TaxShare,
)
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.bank_session import BankSessionRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.metrics.balances import (
    changes_this_month,
    month_end_balances,
    summarise_balances,
)
from backend.services.metrics.cash import cash_left
from backend.services.metrics.kinds import Kind, kind_of
from backend.services.metrics.monthly import last_months
from backend.services.metrics.months import Month
from backend.services.metrics.tax import split_for_tax
from backend.services.settings import SettingsService

HISTORY_MONTHS = 12
LAST_PAYMENTS = 2
# How long before the end of a consent the warning starts.
WARNING_TIME = timedelta(days=14)


class BalanceService:
    """Fetches the data of Balances, and calculates its metrics."""

    def __init__(
        self,
        settings: SettingsService,
        accounts: AccountRepository,
        snapshots: BalanceSnapshotRepository,
        transactions: TransactionRepository,
        sessions: BankSessionRepository,
    ) -> None:
        self.settings = settings
        self.accounts = accounts
        self.snapshots = snapshots
        self.transactions = transactions
        self.sessions = sessions

    def get(self, today: date, now: datetime) -> BalancesOverview:
        """Return the balances of today."""
        settings = self.settings.get()
        months = last_months(
            HISTORY_MONTHS, Month.containing(today, settings.month_start_day)
        )
        accounts = self.accounts.list_all()
        snapshots = self.snapshots.list_since(months[0].last_day)
        balances = summarise_balances(snapshots, today)
        changes = changes_this_month(snapshots, today, settings.month_start_day)
        known = {item.account_id: item for item in balances.accounts}
        consents = {
            item.id: _describe_consent(item, now) for item in self.sessions.list_all()
        }
        transactions = self.transactions.list_until(today)
        payments = _find_last_payments(transactions)
        cards = []
        for account in accounts:
            balance = known.get(account.id)
            cards.append(
                AccountCard(
                    account_id=account.id,
                    name=account.name,
                    bank=account.bank,
                    scope=account.scope,
                    balance=balance.amount if balance else None,
                    share=balance.share if balance else None,
                    change=changes.get(account.id),
                    last_synced_at=account.last_synced_at,
                    last_sync_error=account.last_sync_error,
                    consent=(
                        consents[account.bank_session_id]
                        if account.bank_session_id is not None
                        else None
                    ),
                    last_payments=payments[account.id],
                )
            )
        split = split_for_tax(balances.total, transactions, settings)
        return BalancesOverview(
            total=balances.total,
            tax=TaxShare.model_validate(split),
            cash=cash_left(transactions),
            accounts=cards,
            history=[
                BalanceMonth.model_validate(point)
                for point in month_end_balances(snapshots, accounts, months, today)
            ],
        )


def _find_last_payments(
    transactions: Sequence[Transaction],
) -> defaultdict[UUID | None, list[PaymentInfo]]:
    """Return the latest expenses of each account ID, newest first.

    VAT counts when it is really paid, because that leaves the account.

    Money that came back is not a payment, also if it is in an expense category.

    Args:
        transactions: The transactions, oldest first.
    """
    payments: defaultdict[UUID | None, list[PaymentInfo]] = defaultdict(list)
    for item in reversed(transactions):
        found = payments[item.account_id]
        is_paid = kind_of(item) in (Kind.EXPENSE, Kind.VAT_PAYMENT)
        if is_paid and item.amount < 0 and len(found) < LAST_PAYMENTS:
            found.append(PaymentInfo.model_validate(item))
    return payments


def _describe_consent(item: BankSession, now: datetime) -> ConsentInfo:
    # A bank can end a consent before its date.
    if item.status is not BankSessionStatus.ACTIVE or item.valid_until <= now:
        status = ConsentStatus.EXPIRED
    elif item.valid_until - now <= WARNING_TIME:
        status = ConsentStatus.EXPIRING
    else:
        status = ConsentStatus.HEALTHY
    return ConsentInfo(status=status, valid_until=item.valid_until)
