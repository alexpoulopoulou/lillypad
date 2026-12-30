"""The part of the income that is set aside for tax."""

from collections.abc import Iterable

from backend.models import AppSettings, Transaction
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.kinds import Kind, only

# 100% in basis points.
WHOLE = 10_000


def tax_provision(
    transactions: Iterable[Transaction], settings: AppSettings
) -> ScopedAmount:
    """Return the tax to set aside, for the scope that received the income.

    It is taxable income × tax rate × (1 + prepayment rate). Only categories
    marked taxable count, so uncategorised income doesn't.

    Each scope is rounded once, on its whole income, to the nearest cent. Half a
    cent is rounded up.
    """
    taxable = ScopedAmount.sum(
        (item.scope, item.amount)
        for item in only(Kind.INCOME, transactions)
        if item.category is not None and item.category.is_taxable
    )
    return ScopedAmount(
        business=_provision(taxable.business, settings),
        private=_provision(taxable.private, settings),
    )


def _provision(taxable: int, settings: AppSettings) -> int:
    rate = settings.income_tax_rate_bp * (WHOLE + settings.tax_prepayment_rate_bp)
    # Whole numbers only, because a float can't hold every cent exactly.
    return (2 * taxable * rate + WHOLE**2) // (2 * WHOLE**2)
