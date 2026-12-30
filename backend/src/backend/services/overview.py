"""Builds the Overview screen."""

from backend.models.overview import Overview
from backend.models.schemas import AmountByScope, PeriodInfo
from backend.repositories.transaction import TransactionRepository
from backend.services.metrics.expenses import spending
from backend.services.metrics.periods import Period
from backend.services.metrics.savings import savings
from backend.services.settings import SettingsService


class OverviewService:
    """Fetches the data of the Overview, and calculates its metrics."""

    def __init__(
        self, settings: SettingsService, transactions: TransactionRepository
    ) -> None:
        self.settings = settings
        self.transactions = transactions

    def get(self, period: Period) -> Overview:
        """Return the Overview of a period."""
        settings = self.settings.get()
        items = self.transactions.list_between(period.first_day, period.last_day)
        saved = savings(items, settings)
        return Overview(
            period=PeriodInfo(
                first_day=period.first_day,
                last_day=period.last_day,
                is_one_month=period.is_one_month(settings.month_start_day),
            ),
            savings=AmountByScope.model_validate(saved.after_tax),
            savings_before_tax=AmountByScope.model_validate(saved.before_tax),
            expenses=AmountByScope.model_validate(spending(items)),
        )
