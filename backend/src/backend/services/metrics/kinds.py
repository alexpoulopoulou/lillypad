"""Decides what each transaction counts as."""

from collections.abc import Iterable
from enum import Enum, auto

from backend.models import CategoryType, Transaction


class Kind(Enum):
    """What a transaction counts as. Every transaction has exactly one kind."""

    TRANSFER = auto()
    TAX_PAYMENT = auto()
    VAT_PAYMENT = auto()
    INCOME = auto()
    EXPENSE = auto()


def kind_of(transaction: Transaction) -> Kind:
    """Return what a transaction counts as.

    The category decides, and not the sign: money that comes back in an expense
    category is a refund, and not income. Without a category, the sign decides.
    """
    if transaction.is_transfer:
        return Kind.TRANSFER
    if transaction.is_tax_payment:
        return Kind.TAX_PAYMENT
    if transaction.covered_vat:
        # The VAT of those invoices is already an expense.
        return Kind.VAT_PAYMENT
    if transaction.category is None:
        return Kind.INCOME if transaction.amount > 0 else Kind.EXPENSE
    if transaction.category.type is CategoryType.INCOME:
        return Kind.INCOME
    return Kind.EXPENSE


def only(kind: Kind, transactions: Iterable[Transaction]) -> list[Transaction]:
    """Return the transactions of one kind."""
    return [item for item in transactions if kind_of(item) is kind]
