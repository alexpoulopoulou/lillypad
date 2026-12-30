"""Builds the Insights screen."""

from datetime import date

from backend.models.insights import (
    CashFlowMonth,
    CategoryChange,
    Changes,
    Insights,
    RunwayInfo,
    SpendingSplit,
    WealthMonth,
)
from backend.models.schemas import MonthInfo, PeriodInfo
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.metrics.balances import summarise_balances
from backend.services.metrics.cash_flow import cash_flow, cumulative_wealth
from backend.services.metrics.changes import find_changes
from backend.services.metrics.monthly import months_of_year
from backend.services.metrics.months import Month
from backend.services.metrics.periods import Period
from backend.services.metrics.runway import runway
from backend.services.metrics.spending_split import split_spending
from backend.services.settings import SettingsService


class InsightsService:
    """Fetches the data of Insights, and calculates its metrics."""

    def __init__(
        self,
        settings: SettingsService,
        transactions: TransactionRepository,
        snapshots: BalanceSnapshotRepository,
    ) -> None:
        self.settings = settings
        self.transactions = transactions
        self.snapshots = snapshots

    def get(self, period: Period, today: date) -> Insights:
        """Return Insights for a period."""
        settings = self.settings.get()
        current = Month.containing(today, settings.month_start_day)
        last = Month.containing(period.last_day, settings.month_start_day)
        year = months_of_year(last)
        # The averages and the wealth line need everything since tracking began.
        items = self.transactions.list_until(max(year[-1], current).last_day)
        snapshots = self.snapshots.list_latest(today)
        balance = summarise_balances(snapshots, today).total if snapshots else None
        in_period = [
            item
            for item in items
            if period.first_day <= item.booking_date <= period.last_day
        ]
        changed_month = min(last, current)
        left = runway(balance, items, current, settings.runway_months)
        comparison = find_changes(items, changed_month, today, settings.runway_months)
        return Insights(
            period=PeriodInfo(
                first_day=period.first_day,
                last_day=period.last_day,
                is_one_month=period.is_one_month(settings.month_start_day),
            ),
            cash_flow=[
                CashFlowMonth.model_validate(flow) for flow in cash_flow(items, year)
            ],
            wealth=[
                WealthMonth.model_validate(point)
                for point in cumulative_wealth(items, current)
            ],
            runway=RunwayInfo(
                months=left.months,
                month_count=left.month_count,
                average_expenses=left.average_expenses,
                total_balance=balance,
            ),
            spending=SpendingSplit.model_validate(split_spending(in_period)),
            changes=Changes(
                month=MonthInfo.model_validate(changed_month),
                is_running=changed_month == current,
                month_count=comparison.month_count,
                categories=[
                    CategoryChange.model_validate(change)
                    for change in comparison.changes
                ],
            ),
        )
