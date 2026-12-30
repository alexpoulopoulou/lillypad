"""Builds the Overview screen."""

from collections.abc import Sequence

from backend.models import Transaction
from backend.models.overview import Budget, BudgetCategory, BudgetTotal, Overview
from backend.models.schemas import AmountByScope, PeriodInfo
from backend.repositories.budget_override import BudgetOverrideRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.metrics.budget import budget_table
from backend.services.metrics.expenses import spending, spending_by_category
from backend.services.metrics.months import Month
from backend.services.metrics.periods import Period
from backend.services.metrics.savings import savings
from backend.services.settings import SettingsService


class OverviewService:
    """Fetches the data of the Overview, and calculates its metrics."""

    def __init__(
        self,
        settings: SettingsService,
        transactions: TransactionRepository,
        categories: CategoryRepository,
        overrides: BudgetOverrideRepository,
    ) -> None:
        self.settings = settings
        self.transactions = transactions
        self.categories = categories
        self.overrides = overrides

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
            budget=self._get_budget(period.months(settings.month_start_day), items),
        )

    def _get_budget(self, months: list[Month], items: Sequence[Transaction]) -> Budget:
        overrides = self.overrides.list_between(
            months[0].calendar_month, months[-1].calendar_month
        )
        table = budget_table(self.categories.list_all(), overrides, months, items)
        with_spending = spending_by_category(items).keys()
        return Budget(
            categories=[
                BudgetCategory(
                    category_id=row.category_id,
                    name=row.name,
                    planned=row.planned,
                    actual=row.actual,
                    remaining=row.remaining,
                    has_spending=row.category_id in with_spending,
                )
                for row in table.rows
            ],
            total=BudgetTotal.model_validate(table.total),
        )
