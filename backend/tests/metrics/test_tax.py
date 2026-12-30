import pytest
from factories import make_income_category, make_transaction

from backend.models import AppSettings, IncomeSource, Scope
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.tax import tax_provision

SALARY = make_income_category()
FREELANCE = make_income_category("Freelance", IncomeSource.FREELANCE)
GIFTS = make_income_category("Gifts", IncomeSource.OTHER, is_taxable=False)
RATES = AppSettings(income_tax_rate_bp=2200, tax_prepayment_rate_bp=4000)


def test_provision_is_the_tax_and_its_prepayment() -> None:
    # 220 of tax and 88 of prepayment.
    assert tax_provision([make_transaction(1_000_00, SALARY)], RATES).total == 308_00


def test_provision_belongs_to_the_scope_of_the_income() -> None:
    transactions = [
        make_transaction(1_000_00, SALARY),
        make_transaction(500_00, FREELANCE, scope=Scope.BUSINESS),
    ]

    assert tax_provision(transactions, RATES) == ScopedAmount(
        business=154_00, private=308_00
    )


def test_untaxed_and_uncategorised_income_do_not_count() -> None:
    transactions = [
        make_transaction(100_00, GIFTS),
        make_transaction(100_00),
        make_transaction(100_00, SALARY, is_transfer=True),
    ]

    assert tax_provision(transactions, RATES) == ScopedAmount()


@pytest.mark.parametrize(
    ("amount", "expected"),
    # 30.8% of 1 cent, 2 cents and 1.01.
    [(1, 0), (2, 1), (1_01, 31)],
)
def test_provision_is_rounded_to_the_nearest_cent(amount: int, expected: int) -> None:
    assert tax_provision([make_transaction(amount, SALARY)], RATES).total == expected


def test_half_a_cent_is_rounded_up() -> None:
    half = AppSettings(income_tax_rate_bp=5000, tax_prepayment_rate_bp=0)

    assert tax_provision([make_transaction(3, SALARY)], half).total == 2


def test_rounding_happens_once_and_not_per_transaction() -> None:
    transactions = [make_transaction(1, SALARY) for _ in range(100)]

    assert tax_provision(transactions, RATES).total == 31
