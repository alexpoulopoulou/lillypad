"""Budgets: what was planned, and what was spent."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from backend.models import BudgetOverride, Category, PastBudget, Transaction
from backend.services.metrics.expenses import spending_by_category
from backend.services.metrics.months import Month


@dataclass(frozen=True)
class BudgetLine:
    """What was planned and spent, in cents."""

    planned: int
    actual: int

    @property
    def remaining(self) -> int:
        """What is left of the plan. Below zero if more was spent."""
        return self.planned - self.actual


@dataclass(frozen=True)
class BudgetRow(BudgetLine):
    """The line of one category. Uncategorised expenses have no category."""

    category_id: UUID | None
    name: str | None


@dataclass(frozen=True)
class BudgetTable:
    """The line of every expense category, and their total."""

    rows: list[BudgetRow]
    total: BudgetLine


def budget_table(
    categories: Sequence[Category],
    overrides: Iterable[BudgetOverride],
    past: Sequence[PastBudget],
    months: Sequence[Month],
    transactions: Iterable[Transaction],
) -> BudgetTable:
    """Compare the plan with the spending of a period.

    The table has every expense category, also the ones without spending, and
    then a row for uncategorised expenses with nothing planned. So its total is
    always the spending of the period.

    Args:
        categories: Every category.
        overrides: The budgets that differ in one month.
        past: The budgets from before a change, oldest first.
        months: Every month that the period touches.
        transactions: The transactions of the period.
    """
    planned = planned_budgets(categories, overrides, past, months)
    actual = spending_by_category(transactions)
    rows = [
        BudgetRow(planned[item.id], actual.get(item.id, 0), item.id, item.name)
        for item in sorted(categories, key=lambda item: item.name.casefold())
        if item.id in planned
    ]
    rows.append(BudgetRow(0, actual.get(None, 0), None, None))
    total = BudgetLine(
        planned=sum(row.planned for row in rows), actual=sum(row.actual for row in rows)
    )
    return BudgetTable(rows, total)


def planned_budgets(
    categories: Iterable[Category],
    overrides: Iterable[BudgetOverride],
    past: Sequence[PastBudget],
    months: Sequence[Month],
) -> dict[UUID, int]:
    """Return the planned amount of each expense category ID.

    Args:
        categories: The categories. Income has no budget, so it is left out.
        overrides: The budgets that differ in one month.
        past: The budgets from before a change, oldest first.
        months: Every month that the period touches. Each one counts in full, so
            a budget is never lowered for a part of a month.
    """

    def usual(category_id: UUID, current: int, month: date) -> int:
        """Return the budget of a month without an override."""
        for item in past:
            if item.category_id == category_id and month < item.end_month:
                return item.amount
        return current

    amounts = {(item.category_id, item.month): item.amount for item in overrides}
    return {
        category.id: sum(
            amounts.get(
                (category.id, month),
                usual(category.id, category.monthly_budget, month),
            )
            for month in (item.calendar_month for item in months)
        )
        for category in categories
        if category.monthly_budget is not None
    }
