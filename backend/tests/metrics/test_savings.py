from factories import make_expense_category, make_income_category, make_transaction

from backend.models import AppSettings, Scope
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.savings import savings

SALARY = make_income_category()
FOOD = make_expense_category()
RATES = AppSettings(income_tax_rate_bp=2200, tax_prepayment_rate_bp=4000)


def test_savings_before_and_after_tax() -> None:
    transactions = [
        make_transaction(1_000_00, SALARY, scope=Scope.BUSINESS),
        make_transaction(-100_00, FOOD, scope=Scope.BUSINESS),
        make_transaction(-250_00, FOOD),
        # The provision covers it already.
        make_transaction(-300_00, is_tax_payment=True, scope=Scope.BUSINESS),
        # Business pays private.
        make_transaction(-400_00, is_transfer=True, scope=Scope.BUSINESS),
        make_transaction(400_00, is_transfer=True),
    ]

    result = savings(transactions, RATES)

    assert result.before_tax == ScopedAmount(business=900_00, private=-250_00)
    assert result.after_tax == ScopedAmount(business=592_00, private=-250_00)
    assert result.before_tax.total == 650_00
    assert result.after_tax.total == 342_00


def test_no_transactions() -> None:
    assert savings([], RATES).after_tax == ScopedAmount()
