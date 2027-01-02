import pytest
from factories import make_income_category, make_transaction

from backend.models import AppSettings, IncomeSource, Scope
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.tax import TaxSplit, split_for_tax, tax_provision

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


@pytest.mark.parametrize(
    ("payments", "expected"),
    [
        ([], TaxSplit(308_00, 0, 692_00)),
        ([-100_00, -50_00], TaxSplit(158_00, 0, 842_00)),
        ([-308_00], TaxSplit(0, 0, 1_000_00)),
        # More than the provision, for example for an earlier year.
        ([-400_00], TaxSplit(0, 0, 1_000_00)),
        # A part came back.
        ([-308_00, 8_00], TaxSplit(8_00, 0, 992_00)),
    ],
)
def test_split_for_tax(payments: list[int], expected: TaxSplit) -> None:
    transactions = [
        make_transaction(1_000_00, SALARY),
        *(make_transaction(amount, is_tax_payment=True) for amount in payments),
    ]

    split = split_for_tax(1_000_00, transactions, RATES)

    assert split == expected
    assert split.set_aside + split.yours_to_use == 1_000_00


def test_less_money_than_tax() -> None:
    transactions = [make_transaction(1_000_00, SALARY)]

    assert split_for_tax(100_00, transactions, RATES) == TaxSplit(308_00, 0, -208_00)
