"""Budgets: what was planned, and what was spent."""

from collections.abc import Iterable, Sequence
from uuid import UUID

from backend.models import BudgetOverride, Category
from backend.services.metrics.months import Month


def planned_budgets(
    categories: Iterable[Category],
    overrides: Iterable[BudgetOverride],
    months: Sequence[Month],
) -> dict[UUID, int]:
    """Return the planned amount of each expense category ID.

    Args:
        categories: The categories. Income has no budget, so it is left out.
        overrides: The budgets that differ in one month.
        months: Every month that the period touches. Each one counts in full, so
            a budget is never lowered for a part of a month.
    """
    amounts = {(item.category_id, item.month): item.amount for item in overrides}
    return {
        category.id: sum(
            amounts.get((category.id, month.calendar_month), category.monthly_budget)
            for month in months
        )
        for category in categories
        if category.monthly_budget is not None
    }
