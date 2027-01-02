"""The part of the income that is set aside for tax."""

from collections.abc import Iterable
from dataclasses import dataclass

from backend.models import AppSettings, Transaction
from backend.services.metrics.amounts import ScopedAmount
from backend.services.metrics.kinds import Kind, only

# 100% in basis points.
WHOLE = 10_000


@dataclass(frozen=True)
class TaxSplit:
    """The total balance, split into what is owed as tax and what is free.

    Attributes:
        set_aside: The part for tax, in cents. Never below zero.
        vat: The part for VAT of invoices that is not paid yet, in cents.
        yours_to_use: The rest. Below zero if the accounts hold less than both.
    """

    set_aside: int
    vat: int
    yours_to_use: int


def split_for_tax(
    total_balance: int, transactions: Iterable[Transaction], settings: AppSettings
) -> TaxSplit:
    """Split the total balance into the parts for tax and VAT, and the rest.

    The part for tax is the provision on all taxable income since tracking
    began, minus the tax payments. Money back from the tax office lowers the
    payments. Tax from before tracking began is not known, so it is not there.

    Args:
        total_balance: The balance of all accounts together.
        transactions: Every transaction since tracking began.
        settings: The current tax rates, which count for all the income.
    """
    items = list(transactions)
    paid = -sum(item.amount for item in only(Kind.TAX_PAYMENT, items))
    set_aside = max(0, tax_provision(items, settings).total - paid)
    vat = sum(
        item.vat.amount
        for item in only(Kind.INCOME, items)
        if item.vat is not None and item.vat.payment_id is None
    )
    return TaxSplit(set_aside, vat, total_balance - set_aside - vat)


def tax_provision(
    transactions: Iterable[Transaction], settings: AppSettings
) -> ScopedAmount:
    """Return the tax to set aside, for the scope that received the income.

    It is taxable income × tax rate × (1 + prepayment rate). Only categories
    marked taxable count, so uncategorised income doesn't. VAT is not income, so
    it is taken off first.

    Each scope is rounded once, on its whole income, to the nearest cent. Half a
    cent is rounded up.
    """
    taxable = ScopedAmount.sum(
        (item.scope, item.amount - (item.vat.amount if item.vat else 0))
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
