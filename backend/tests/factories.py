"""Makes objects for the tests. The metrics use them without a database."""

from datetime import date
from uuid import UUID, uuid7

from sqlalchemy.orm import Session

from backend.models import (
    Account,
    BalanceSnapshot,
    Base,
    Category,
    CategoryType,
    IncomeSource,
    MonthBudget,
    Scope,
    Transaction,
)

DAY = date(2026, 1, 15)


def make_budget(amount: int, month: date = date(2020, 1, 1)) -> MonthBudget:
    return MonthBudget(month=month, amount=amount)


def make_expense_category(
    name: str = "Food",
    budget: int = 100_00,
    type: CategoryType = CategoryType.VARIABLE,
) -> Category:
    return Category(id=uuid7(), name=name, type=type, budgets=[make_budget(budget)])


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


def save(session: Session, *items: Base) -> None:
    """Save objects, so that a request to the API finds them."""
    for item in items:
        if isinstance(item, Transaction) and item.bank_transaction_id is None:
            # The database wants an account and a bank ID for any other one.
            item.is_manual = True
        session.add(item)
    session.commit()


def make_account(name: str = "One", scope: Scope = Scope.PRIVATE) -> Account:
    return Account(id=uuid7(), name=name, bank="Test Bank", scope=scope)


def make_bank_transaction(
    account: Account, amount: int, category: Category | None = None, day: date = DAY
) -> Transaction:
    item = make_transaction(amount, category, day, account.scope)
    item.account_id = account.id
    item.bank_transaction_id = str(uuid7())
    return item
