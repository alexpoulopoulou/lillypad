"""The response of the Overview screen."""

from uuid import UUID

from backend.models.schemas import AmountByScope, MonthInfo, PeriodInfo, Schema


class BudgetTotal(Schema):
    """What was planned and spent. The rest is below zero if more was spent."""

    planned: int
    actual: int
    remaining: int


class BudgetCategory(BudgetTotal):
    """The budget of one category.

    Attributes:
        category_id: `None` for uncategorised expenses.
        group: The name of the group that the category belongs to, if any.
        has_spending: If the category has any expense, refund or VAT of an
            invoice in the period.
            The table hides the other categories, but the total has their budget.
    """

    category_id: UUID | None
    name: str | None
    group: str | None
    has_spending: bool


class Budget(Schema):
    """The budget table: every expense category by name, and the total."""

    categories: list[BudgetCategory]
    total: BudgetTotal


class IncomeMonth(Schema):
    """The income of one month before tax, by source."""

    month: MonthInfo
    employer: int
    freelance: int
    other: int


class ExpensesMonth(Schema):
    """The expenses of one month, by type."""

    month: MonthInfo
    fixed: int
    variable: int
    uncategorised: int


class Overview(Schema):
    """What the Overview shows for a period.

    Attributes:
        savings: Income − tax provision − expenses.
        savings_before_tax: Income − expenses.
        expenses: The spending, without tax payments.
        budget: The plan of the period. Its total matches the expenses.
        income_by_month: The last 12 months up to today, whatever the period is.
        expenses_by_month: The same months.
    """

    period: PeriodInfo
    savings: AmountByScope
    savings_before_tax: AmountByScope
    expenses: AmountByScope
    budget: Budget
    income_by_month: list[IncomeMonth]
    expenses_by_month: list[ExpensesMonth]
