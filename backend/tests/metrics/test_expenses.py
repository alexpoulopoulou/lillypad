from factories import make_expense_category, make_income_category, make_transaction

from backend.models import Scope
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.expenses import (
    cash_expenses,
    spending,
    spending_by_category,
)

FOOD = make_expense_category("Food")
RENT = make_expense_category("Rent")
SALARY = make_income_category()


def test_expenses_count_by_scope() -> None:
    transactions = [
        make_transaction(-30_00, FOOD),
        make_transaction(-500_00, RENT, scope=Scope.BUSINESS),
        make_transaction(-5_00),
    ]

    assert spending(transactions) == ScopedAmount(business=500_00, private=35_00)
    assert cash_expenses(transactions) == spending(transactions)


def test_refund_lowers_its_category() -> None:
    transactions = [make_transaction(-30_00, FOOD), make_transaction(10_00, FOOD)]

    assert spending(transactions).total == 20_00
    assert spending_by_category(transactions) == {FOOD.id: 20_00}


def test_refund_without_an_expense_is_below_zero() -> None:
    assert spending([make_transaction(10_00, FOOD)]).total == -10_00


def test_transfers_and_income_do_not_count() -> None:
    transactions = [
        make_transaction(-100_00, is_transfer=True),
        make_transaction(1_000_00, SALARY),
        make_transaction(-1_00, SALARY),
        make_transaction(5_00),
    ]

    assert cash_expenses(transactions).total == 0
    assert spending_by_category(transactions) == {}


def test_tax_payments_count_only_as_cash() -> None:
    transactions = [
        make_transaction(-30_00, FOOD),
        make_transaction(-200_00, is_tax_payment=True, scope=Scope.BUSINESS),
        make_transaction(-50_00, FOOD, is_tax_payment=True),
    ]

    assert spending(transactions) == ScopedAmount(private=30_00)
    assert cash_expenses(transactions) == ScopedAmount(business=200_00, private=80_00)
    assert spending_by_category(transactions) == {FOOD.id: 30_00}


def test_categories_add_up_to_the_total() -> None:
    transactions = [
        make_transaction(-30_00, FOOD),
        make_transaction(-500_00, RENT),
        make_transaction(-5_00),
    ]

    by_category = spending_by_category(transactions)

    assert by_category == {FOOD.id: 30_00, RENT.id: 500_00, None: 5_00}
    assert sum(by_category.values()) == spending(transactions).total
