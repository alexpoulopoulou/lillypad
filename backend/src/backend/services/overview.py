"""Builds the Overview screen."""

from collections.abc import Sequence
from datetime import date

from backend.models import Transaction
from backend.models.overview import (
    Budget,
    BudgetCategory,
    BudgetTotal,
    ExpensesMonth,
    IncomeMonth,
    Overview,
)
from backend.models.schemas import AmountByScope, MonthInfo, PeriodInfo
from backend.repositories.budget_override import BudgetOverrideRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.past_budget import PastBudgetRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.metrics.budget import budget_table
from backend.services.metrics.expenses import spending, spending_by_category
from backend.services.metrics.monthly import last_months
from backend.services.metrics.months import Month
from backend.services.metrics.periods import Period
from backend.services.metrics.savings import savings
from backend.services.metrics.series import income_series, spending_series
from backend.services.settings import SettingsService

CHART_MONTHS = 12


class OverviewService:
    """Fetches the data of the Overview, and calculates its metrics."""

    def __init__(
        self,
        settings: SettingsService,
        transactions: TransactionRepository,
        categories: CategoryRepository,
        overrides: BudgetOverrideRepository,
        past_budgets: PastBudgetRepository,
    ) -> None:
        self.settings = settings
        self.transactions = transactions
        self.categories = categories
        self.overrides = overrides
        self.past_budgets = past_budgets

    def get(self, period: Period, today: date) -> Overview:
        """Return the Overview of a period. Its charts end with today's month."""
        settings = self.settings.get()
        items = self.transactions.list_between(period.first_day, period.last_day)
        saved = savings(items, settings)
        current = Month.containing(today, settings.month_start_day)
        chart_months = last_months(CHART_MONTHS, current)
        chart_items = self.transactions.list_between(
            chart_months[0].first_day, current.last_day
        )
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
            income_by_month=[
                IncomeMonth(month=MonthInfo.model_validate(month), **amounts)
                for month, amounts in income_series(chart_items, chart_months).items()
            ],
            expenses_by_month=[
                ExpensesMonth(month=MonthInfo.model_validate(month), **amounts)
                for month, amounts in spending_series(chart_items, chart_months).items()
            ],
        )

    def _get_budget(self, months: list[Month], items: Sequence[Transaction]) -> Budget:
        overrides = self.overrides.list_between(
            months[0].calendar_month, months[-1].calendar_month
        )
        past = self.past_budgets.list_since(months[0].calendar_month)
        table = budget_table(self.categories.list_all(), overrides, past, months, items)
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
