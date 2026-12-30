"""Builds the Balances screen."""

from datetime import date

from backend.models.balances import (
    AccountCard,
    BalanceMonth,
    BalancesOverview,
    TaxShare,
)
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.metrics.balances import (
    changes_this_month,
    month_end_balances,
    summarise_balances,
)
from backend.services.metrics.monthly import last_months
from backend.services.metrics.months import Month
from backend.services.metrics.tax import split_for_tax
from backend.services.settings import SettingsService

HISTORY_MONTHS = 12


class BalanceService:
    """Fetches the data of Balances, and calculates its metrics."""

    def __init__(
        self,
        settings: SettingsService,
        accounts: AccountRepository,
        snapshots: BalanceSnapshotRepository,
        transactions: TransactionRepository,
    ) -> None:
        self.settings = settings
        self.accounts = accounts
        self.snapshots = snapshots
        self.transactions = transactions

    def get(self, today: date) -> BalancesOverview:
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
                )
            )
        split = split_for_tax(
            balances.total, self.transactions.list_until(today), settings
        )
        return BalancesOverview(
            total=balances.total,
            tax=TaxShare.model_validate(split),
            accounts=cards,
            history=[
                BalanceMonth.model_validate(point)
                for point in month_end_balances(snapshots, accounts, months, today)
            ],
        )
