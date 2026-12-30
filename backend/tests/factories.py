"""Makes objects for the tests of the metrics, which need no database."""

from datetime import date
from uuid import UUID, uuid7

from backend.models import (
    BalanceSnapshot,
    Category,
    CategoryType,
    IncomeSource,
    Scope,
    Transaction,
)

DAY = date(2026, 1, 15)


def make_expense_category(
    name: str = "Food",
    budget: int = 100_00,
    type: CategoryType = CategoryType.VARIABLE,
) -> Category:
    return Category(id=uuid7(), name=name, type=type, monthly_budget=budget)


def make_income_category(
    name: str = "Salary",
    source: IncomeSource = IncomeSource.EMPLOYER,
    is_taxable: bool = True,
) -> Category:
    return Category(
        id=uuid7(),
        name=name,
        type=CategoryType.INCOME,
        income_source=source,
        is_taxable=is_taxable,
    )


def make_transaction(
    amount: int,
    category: Category | None = None,
    day: date = DAY,
    scope: Scope = Scope.PRIVATE,
    is_transfer: bool = False,
    is_tax_payment: bool = False,
) -> Transaction:
    return Transaction(
        amount=amount,
        category=category,
        booking_date=day,
        scope=scope,
        is_transfer=is_transfer,
        is_tax_payment=is_tax_payment,
    )


def make_snapshot(account_id: UUID, day: date, amount: int) -> BalanceSnapshot:
    return BalanceSnapshot(account_id=account_id, date=day, amount=amount)
