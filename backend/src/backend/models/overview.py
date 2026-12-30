"""The response of the Overview screen."""

from uuid import UUID

from backend.models.schemas import AmountByScope, PeriodInfo, Schema


class BudgetTotal(Schema):
    """What was planned and spent. The rest is below zero if more was spent."""

    planned: int
    actual: int
    remaining: int


class BudgetCategory(BudgetTotal):
    """The budget of one category.

    Attributes:
        category_id: `None` for uncategorised expenses.
        has_spending: If the category has any expense or refund in the period.
            The table hides the other categories, but the total has their budget.
    """

    category_id: UUID | None
    name: str | None
    has_spending: bool


class Budget(Schema):
    """The budget table: every expense category by name, and the total."""

    categories: list[BudgetCategory]
    total: BudgetTotal


class Overview(Schema):
    """What the Overview shows for a period.

    Attributes:
        savings: Income − tax provision − expenses.
        savings_before_tax: Income − expenses.
        expenses: The spending, without tax payments.
        budget: The plan of the period. Its total matches the expenses.
    """

    period: PeriodInfo
    savings: AmountByScope
    savings_before_tax: AmountByScope
    expenses: AmountByScope
    budget: Budget
