from factories import make_expense_category, make_income_category, make_transaction

from backend.models import IncomeSource, Scope
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.income import income, income_by_source

SALARY = make_income_category()
FREELANCE = make_income_category("Freelance", IncomeSource.FREELANCE)
GIFTS = make_income_category("Gifts", IncomeSource.OTHER, is_taxable=False)
FOOD = make_expense_category()


def test_income_categories_count_by_scope() -> None:
    transactions = [
        make_transaction(1_000_00, SALARY),
        make_transaction(500_00, FREELANCE, scope=Scope.BUSINESS),
        make_transaction(20_00, GIFTS),
        # Income that had to be paid back.
        make_transaction(-100_00, SALARY),
    ]

    assert income(transactions) == ScopedAmount(business=500_00, private=920_00)
    assert income(transactions).total == 1_420_00


def test_uncategorised_money_counts_only_when_it_came_in() -> None:
    transactions = [make_transaction(10_00), make_transaction(-5_00)]

    assert income(transactions).total == 10_00


def test_transfers_refunds_and_tax_do_not_count() -> None:
    transactions = [
        make_transaction(100_00, is_transfer=True),
        make_transaction(100_00, SALARY, is_transfer=True),
        make_transaction(10_00, FOOD),
        make_transaction(30_00, is_tax_payment=True),
    ]

    assert income(transactions).total == 0


def test_income_by_source() -> None:
    transactions = [
        make_transaction(1_000_00, SALARY),
        make_transaction(20_00, GIFTS),
        make_transaction(3_00),
    ]

    assert income_by_source(transactions) == {
        IncomeSource.EMPLOYER: 1_000_00,
        IncomeSource.FREELANCE: 0,
        IncomeSource.OTHER: 23_00,
    }
    assert sum(income_by_source(transactions).values()) == income(transactions).total


def test_no_transactions() -> None:
    assert income([]) == ScopedAmount()
