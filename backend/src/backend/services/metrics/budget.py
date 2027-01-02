"""Budgets: what was planned, and what was spent."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from uuid import UUID

from backend.models import Category, Transaction
from backend.services.metrics.expenses import spending_by_category
from backend.services.metrics.kinds import Kind, only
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
    group: str | None


@dataclass(frozen=True)
class BudgetTable:
    """The line of every expense category, and their total."""

    rows: list[BudgetRow]
    total: BudgetLine


def budget_table(
    categories: Sequence[Category],
    months: Sequence[Month],
    transactions: Iterable[Transaction],
) -> BudgetTable:
    """Compare the plan with the spending of a period.

    The table has every expense category, also the ones without spending, and
    then a row for uncategorised expenses with nothing planned. So its total is
    always the spending of the period.

    The VAT of the invoices of the period is planned too, on top of the budget.

    Args:
        categories: Every category.
        months: Every month that the period touches.
        transactions: The transactions of the period.
    """
    planned = planned_budgets(categories, months)
    items = list(transactions)
    for category_id, amount in planned_vat(items).items():
        planned[category_id] += amount
    actual = spending_by_category(items)
    rows = [
        BudgetRow(
            planned[item.id],
            actual.get(item.id, 0),
            item.id,
            item.name,
            item.group.name if item.group else None,
        )
        for item in sorted(categories, key=lambda item: item.name.casefold())
        if item.id in planned
    ]
    rows.append(BudgetRow(0, actual.get(None, 0), None, None, None))
    total = BudgetLine(
        planned=sum(row.planned for row in rows), actual=sum(row.actual for row in rows)
    )
    return BudgetTable(rows, total)


def planned_vat(transactions: Iterable[Transaction]) -> dict[UUID, int]:
    """Return the VAT of the invoices, by the ID of its category.

    It stays planned after it is paid, to compare it with what was paid.
    """
    totals: defaultdict[UUID, int] = defaultdict(int)
    for item in only(Kind.INCOME, transactions):
        if item.vat is not None:
            totals[item.vat.category_id] += item.vat.amount
    return dict(totals)


def planned_budgets(
    categories: Iterable[Category],
    months: Sequence[Month],
) -> dict[UUID, int]:
    """Return the planned amount of each expense category ID.

    Args:
        categories: The categories. Income has no budget, so it is left out.
        months: Every month that the period touches. Each one counts in full, so
            a budget is never lowered for a part of a month.
    """
    planned: dict[UUID, int] = {}
    for category in categories:
        amounts = [category.budget_in(month.calendar_month) for month in months]
        known = [amount for amount in amounts if amount is not None]
        if known:
            planned[category.id] = sum(known)
    return planned
