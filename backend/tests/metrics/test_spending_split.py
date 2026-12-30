from factories import make_expense_category, make_income_category, make_transaction

from backend.models import CategoryType
from backend.services.metrics.expenses import spending
from backend.services.metrics.series import SpendingType
from backend.services.metrics.spending_split import (
    CategoryAmount,
    SpendingPart,
    split_spending,
)

RENT = make_expense_category("Rent", type=CategoryType.FIXED)
FOOD = make_expense_category("Food")
FUN = make_expense_category("Fun")
BUS = make_expense_category("Bus")
SHOES = make_expense_category("Shoes")


def test_split_by_type_with_the_largest_categories() -> None:
    transactions = [
        make_transaction(-500_00, RENT),
        make_transaction(-20_00, BUS),
        make_transaction(-80_00, FOOD),
        make_transaction(-15_00, FOOD),
        make_transaction(-90_00, FUN),
        # More came back than went out.
        make_transaction(40_00, SHOES),
        make_transaction(-7_00),
        make_transaction(1_000_00, make_income_category()),
        make_transaction(-99_00, is_tax_payment=True),
    ]

    split = split_spending(transactions)

    assert split == {
        SpendingType.FIXED: SpendingPart(
            500_00, [CategoryAmount(RENT.id, "Rent", 500_00)]
        ),
        SpendingType.VARIABLE: SpendingPart(
            165_00,
            [
                CategoryAmount(FOOD.id, "Food", 95_00),
                CategoryAmount(FUN.id, "Fun", 90_00),
            ],
        ),
        SpendingType.UNCATEGORISED: SpendingPart(7_00, []),
    }
    total = sum(part.total for part in split.values())
    assert total == spending(transactions).total


def test_no_spending() -> None:
    assert set(split_spending([])) == set(SpendingType)
    assert all(part == SpendingPart(0, []) for part in split_spending([]).values())
