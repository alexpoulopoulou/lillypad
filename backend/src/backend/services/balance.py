"""Builds the Balances screen."""

from datetime import date

from backend.models.balances import AccountCard, BalancesOverview
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.services.metrics.balances import summarise_balances


class BalanceService:
    """Fetches the data of Balances, and calculates its metrics."""

    def __init__(
        self, accounts: AccountRepository, snapshots: BalanceSnapshotRepository
    ) -> None:
        self.accounts = accounts
        self.snapshots = snapshots

    def get(self, today: date) -> BalancesOverview:
        """Return the balances of today."""
        balances = summarise_balances(self.snapshots.list_latest(today), today)
        known = {item.account_id: item for item in balances.accounts}
        cards = []
        for account in self.accounts.list_all():
            balance = known.get(account.id)
            cards.append(
                AccountCard(
                    account_id=account.id,
                    name=account.name,
                    bank=account.bank,
                    scope=account.scope,
                    balance=balance.amount if balance else None,
                    share=balance.share if balance else None,
                )
            )
        return BalancesOverview(total=balances.total, accounts=cards)
