"""Builds the Insights screen."""

from datetime import date

from backend.models.insights import CashFlowMonth, Insights, WealthMonth
from backend.repositories.transaction import TransactionRepository
from backend.services.metrics.cash_flow import cash_flow, cumulative_wealth
from backend.services.metrics.monthly import months_of_year
from backend.services.metrics.months import Month
from backend.services.metrics.periods import Period
from backend.services.settings import SettingsService


class InsightsService:
    """Fetches the data of Insights, and calculates its metrics."""

    def __init__(
        self, settings: SettingsService, transactions: TransactionRepository
    ) -> None:
        self.settings = settings
        self.transactions = transactions

    def get(self, period: Period, today: date) -> Insights:
        """Return Insights for a period."""
        settings = self.settings.get()
        current = Month.containing(today, settings.month_start_day)
        last = Month.containing(period.last_day, settings.month_start_day)
        year = months_of_year(last)
        # The averages and the wealth line need everything since tracking began.
        items = self.transactions.list_until(max(year[-1], current).last_day)
        return Insights(
            cash_flow=[
                CashFlowMonth.model_validate(flow) for flow in cash_flow(items, year)
            ],
            wealth=[
                WealthMonth.model_validate(point)
                for point in cumulative_wealth(items, current)
            ],
        )
