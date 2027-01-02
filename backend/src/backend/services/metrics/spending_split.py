"""How much of the spending is fixed, and how much is variable."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from backend.models import Transaction
from backend.services.metrics.expenses import expenses_of, spending_by_category
from backend.services.metrics.series import (
    SpendingType,
    spending_by_type,
    spending_type_of,
)

LARGEST_COUNT = 2


@dataclass(frozen=True)
class CategoryAmount:
    """The spending of one category, in cents."""

    category_id: UUID
    name: str
    amount: int


@dataclass(frozen=True)
class SpendingPart:
    """The spending of one type.

    Attributes:
        total: The spending in cents. The parts add up to the whole spending.
        largest: The two categories with the most spending, largest first.
            Categories without spending are left out.
    """

    total: int
    largest: list[CategoryAmount]


def split_spending(
    transactions: Sequence[Transaction],
) -> dict[SpendingType, SpendingPart]:
    """Split the spending of a period by type."""
    amounts = spending_by_category(transactions)
    categories = {
        item.category.id: (item.category.name, spending_type_of(item))
        for item in expenses_of(transactions)
        if item.category is not None
    }
    largest: dict[SpendingType, list[CategoryAmount]] = {
        spending_type: [] for spending_type in SpendingType
    }
    for category_id, amount in amounts.items():
        if category_id is not None and amount > 0:
            name, spending_type = categories[category_id]
            largest[spending_type].append(CategoryAmount(category_id, name, amount))
    return {
        spending_type: SpendingPart(
            total,
            sorted(largest[spending_type], key=lambda item: (-item.amount, item.name))[
                :LARGEST_COUNT
            ],
        )
        for spending_type, total in spending_by_type(transactions).items()
    }
