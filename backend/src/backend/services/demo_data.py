"""Creates made-up data, to try the app before a bank is connected."""

from calendar import monthrange
from collections import defaultdict
from collections.abc import Iterator
from datetime import date, timedelta
from itertools import count
from random import Random
from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import ConflictError
from backend.models import (
    Account,
    BalanceSnapshot,
    Category,
    CategoryGroup,
    CategoryType,
    IncomeSource,
    MonthBudget,
    Scope,
    Transaction,
)
from backend.repositories.account import AccountRepository
from backend.repositories.balance_snapshot import BalanceSnapshotRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.transaction import TransactionRepository

MONTHS = 12
# The balance of each account before the first transaction, in cents.
OPENING_BALANCES = {
    "Demo current": 4_000_00,
    "Demo card": 500_00,
    "Demo work": 6_000_00,
}


class DemoDataService:
    """Fills an empty database with made-up data."""

    def __init__(
        self,
        session: Session,
        accounts: AccountRepository,
        categories: CategoryRepository,
        transactions: TransactionRepository,
        balances: BalanceSnapshotRepository,
    ) -> None:
        self.session = session
        self.accounts = accounts
        self.categories = categories
        self.transactions = transactions
        self.balances = balances

    def create(self, today: date) -> int:
        """Create accounts, categories, transactions and balances.

        The data covers the calendar month of today and the 11 months before
        it. The same day always gives the same data.

        Returns:
            The number of transactions.

        Raises:
            ConflictError: If there is any data, because it could be real.
        """
        for repository in (self.accounts, self.categories, self.transactions):
            if repository.has_rows():
                raise ConflictError(
                    "The database is not empty. Demo data is only for an empty one."
                )

        accounts = self._create_accounts()
        first_day = _months_until(today)[0]
        categories = self._create_categories(first_day)
        transactions = [
            transaction
            for transaction in _make_transactions(today, accounts, categories)
            if transaction.booking_date <= today
        ]
        for transaction in transactions:
            self.transactions.add(transaction)
        self.transactions.flush()
        _pair_transfers(transactions)
        self._create_balances(accounts, transactions, first_day, today)
        self.session.commit()
        return len(transactions)

    def _create_accounts(self) -> dict[str, UUID]:
        scopes = {"Demo work": Scope.BUSINESS}
        return {
            name: self.accounts.save(
                Account(
                    name=name, bank="Demo Bank", scope=scopes.get(name, Scope.PRIVATE)
                )
            ).id
            for name in OPENING_BALANCES
        }

    def _create_categories(self, first_month: date) -> dict[str, UUID]:
        home, food, travel = (
            CategoryGroup(name=name) for name in ("Home", "Food", "Travel")
        )
        expenses = [
            ("Rent", CategoryType.FIXED, 600_00, home),
            ("Phone", CategoryType.FIXED, 20_00, home),
            ("Work tools", CategoryType.FIXED, 40_00, None),
            ("Groceries", CategoryType.VARIABLE, 250_00, food),
            ("Eating out", CategoryType.VARIABLE, 80_00, food),
            ("Transport", CategoryType.VARIABLE, 60_00, travel),
            # Never used, for the categories without spending.
            ("Holidays", CategoryType.VARIABLE, 100_00, travel),
        ]
        incomes = [
            ("Salary", IncomeSource.EMPLOYER, True),
            ("Freelance", IncomeSource.FREELANCE, True),
            ("Gifts received", IncomeSource.OTHER, False),
        ]
        categories = [
            Category(
                name=name,
                type=kind,
                group=group,
                budgets=[MonthBudget(month=first_month, amount=budget)],
            )
            for name, kind, budget, group in expenses
        ] + [
            Category(
                name=name,
                type=CategoryType.INCOME,
                income_source=source,
                is_taxable=is_taxable,
            )
            for name, source, is_taxable in incomes
        ]
        return {
            category.name: self.categories.save(category).id for category in categories
        }

    def _create_balances(
        self,
        accounts: dict[str, UUID],
        transactions: list[Transaction],
        first_day: date,
        today: date,
    ) -> None:
        """Save a balance for every day, which matches the transactions."""
        changes: defaultdict[tuple[UUID | None, date], int] = defaultdict(int)
        for transaction in transactions:
            changes[transaction.account_id, transaction.booking_date] += (
                transaction.amount
            )
        for name, account_id in accounts.items():
            amount = OPENING_BALANCES[name]
            for offset in range((today - first_day).days + 1):
                day = first_day + timedelta(days=offset)
                amount += changes[account_id, day]
                self.balances.add(
                    BalanceSnapshot(account_id=account_id, date=day, amount=amount)
                )


def _months_until(today: date) -> list[date]:
    """Return the first day of the last 12 calendar months, oldest first."""
    last = today.year * 12 + today.month - 1
    return [
        date(index // 12, index % 12 + 1, 1)
        for index in range(last - MONTHS + 1, last + 1)
    ]


def _make_transactions(
    today: date, accounts: dict[str, UUID], categories: dict[str, UUID]
) -> Iterator[Transaction]:
    """Make the transactions of every month, also the ones after today."""
    # Not for security: the same seed gives the same data every time.
    random = Random(1)
    numbers = count(1)

    def make(
        account: str,
        day: date,
        amount: int,
        description: str,
        category: str | None = None,
        *,
        is_transfer: bool = False,
        is_tax_payment: bool = False,
    ) -> Transaction:
        return Transaction(
            account_id=accounts[account],
            bank_transaction_id=f"demo-{next(numbers)}",
            booking_date=day,
            amount=amount,
            description=description,
            counterparty=f"Demo {description}",
            category_id=categories[category] if category else None,
            is_transfer=is_transfer,
            is_tax_payment=is_tax_payment,
        )

    def any_day(month: date) -> date:
        return month.replace(day=random.randint(1, monthrange(*_year_month(month))[1]))

    def spend(lowest: int, highest: int) -> int:
        return -random.randint(lowest * 100, highest * 100)

    for number, month in enumerate(_months_until(today)):
        first, second = month, month.replace(day=2)
        yield make("Demo current", first, 1_500_00, "Employer", "Salary")
        yield make("Demo current", second, -600_00, "Landlord", "Rent")
        yield make("Demo card", month.replace(day=5), -19_99, "Phone company", "Phone")
        yield make("Demo work", second, -35_00, "Software shop", "Work tools")
        yield make(
            "Demo work", month.replace(day=15), -spend(400, 900), "Client", "Freelance"
        )
        for _ in range(5):
            yield make(
                "Demo card", any_day(month), spend(20, 70), "Supermarket", "Groceries"
            )
        for _ in range(3):
            yield make(
                "Demo card", any_day(month), spend(10, 40), "Restaurant", "Eating out"
            )
        for _ in range(4):
            yield make(
                "Demo card", any_day(month), spend(2, 20), "Bus and taxi", "Transport"
            )

        # A top-up of the card, which arrives a day later.
        yield make("Demo current", first, -500_00, "Top-up", is_transfer=True)
        yield make("Demo card", second, 500_00, "Top-up", is_transfer=True)

        yield make("Demo card", any_day(month), spend(5, 50), "Unknown shop")
        yield Transaction(
            booking_date=any_day(month),
            amount=spend(5, 15),
            description="Cash at the market",
            category_id=categories["Groceries"],
            scope=Scope.PRIVATE,
            is_manual=True,
        )
        if number % 3 == 0:
            day = month.replace(day=8)
            yield make("Demo card", day, 15_00, "Supermarket refund", "Groceries")
            day = month.replace(day=12)
            yield make("Demo work", day, -300_00, "Tax office", is_tax_payment=True)
        if number % 4 == 1:
            day = month.replace(day=6)
            yield make("Demo current", day, 50_00, "Family", "Gifts received")
            yield make("Demo current", day, 25_00, "Unknown sender")


def _pair_transfers(transactions: list[Transaction]) -> None:
    """Link the two sides of every transfer, which follow each other in the list."""
    transfers = [item for item in transactions if item.is_transfer]
    # On the first of a month, the second side has not arrived yet.
    for sent, received in zip(transfers[::2], transfers[1::2], strict=False):
        sent.transfer_pair_id = received.id
        received.transfer_pair_id = sent.id


def _year_month(day: date) -> tuple[int, int]:
    return day.year, day.month
