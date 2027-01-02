"""Keeps the VAT of invoices, and the payments that cover it."""

from collections.abc import Sequence
from datetime import date
from uuid import UUID

from backend.exceptions import ValidationError
from backend.models import (
    Category,
    CategoryGroup,
    CategoryType,
    IncomeSource,
    InvoiceVat,
    MonthBudget,
    Scope,
    Transaction,
)
from backend.models.transaction_schemas import TransactionItem, VatChange
from backend.repositories.category import CategoryRepository
from backend.repositories.category_group import CategoryGroupRepository
from backend.repositories.invoice_vat import InvoiceVatRepository
from backend.repositories.transaction import TransactionRepository

CATEGORY_NAME = "VAT"
GROUP_NAME = "Business"


class VatService:
    """Keeps the VAT of invoices. The service that calls it commits."""

    def __init__(
        self,
        vats: InvoiceVatRepository,
        transactions: TransactionRepository,
        categories: CategoryRepository,
        groups: CategoryGroupRepository,
    ) -> None:
        self.vats = vats
        self.transactions = transactions
        self.categories = categories
        self.groups = groups

    def list_invoices(self, payment_id: UUID | None) -> list[TransactionItem]:
        """Return the income with unpaid VAT, and what the payment covers."""
        return [
            TransactionItem.model_validate(item)
            for item in self.vats.list_invoices(payment_id)
        ]

    def update(self, item: Transaction, change: VatChange) -> None:
        """Change the VAT of a saved transaction, and keep the rest correct.

        Another category, amount or mark can mean that the transaction has no
        VAT any more, or pays none. Then that is removed.

        Raises:
            ValidationError: If the transaction can't have VAT or pay it, or the
                amount or an invoice doesn't fit.
        """
        category = (
            self.categories.get_by_id(item.category_id) if item.category_id else None
        )
        self._update_invoice(item, change, category)
        self._update_payment(item, change, category)

    def release(self, item: Transaction) -> None:
        """Remove the VAT and the payment of a transaction, before it is deleted."""
        self._set_amount(item, None)
        self._cover(item, [])

    def get_category(self) -> Category:
        """Return the category of the VAT, and make it the first time.

        An expense category that already has the name becomes it.

        Raises:
            ValidationError: If an income category has the name.
        """
        categories = self.categories.list_all()
        for category in categories:
            if category.is_vat:
                return category
        for category in categories:
            if category.name.casefold() == CATEGORY_NAME.casefold():
                if category.type is CategoryType.INCOME:
                    raise ValidationError(
                        f"Rename the income {category.name} first, because VAT is an"
                        " expense."
                    )
                category.is_vat = True
                return self.categories.save(category)
        return self.categories.save(
            Category(
                name=CATEGORY_NAME,
                type=CategoryType.VARIABLE,
                group=self._get_group(),
                default_scope=Scope.BUSINESS,
                is_vat=True,
                # Nothing is planned until somebody does, for any month.
                budgets=[MonthBudget(month=date(2000, 1, 1), amount=0)],
            )
        )

    def _get_group(self) -> CategoryGroup:
        for group in self.groups.list_all():
            if group.name.casefold() == GROUP_NAME.casefold():
                return group
        return self.groups.save(CategoryGroup(name=GROUP_NAME))

    def _update_invoice(
        self, item: Transaction, change: VatChange, category: Category | None
    ) -> None:
        can_have_vat = (
            _is_counted(item)
            and item.amount > 0
            and category is not None
            and category.income_source is IncomeSource.FREELANCE
        )
        amount = item.vat.amount if item.vat else None
        if "vat_amount" in change.model_fields_set:
            amount = change.vat_amount
            if amount is not None and not can_have_vat:
                raise ValidationError("Only freelance income can include VAT.")
        if not can_have_vat:
            amount = None
        if amount is not None and not 0 < amount < item.amount:
            raise ValidationError("The VAT must be a part of the amount.")
        self._set_amount(item, amount)

    def _set_amount(self, item: Transaction, amount: int | None) -> None:
        payment_id = item.vat.payment_id if item.vat else None
        if amount is None:
            item.vat = None
        elif item.vat is None:
            item.vat = InvoiceVat(amount=amount, category_id=self.get_category().id)
        else:
            item.vat.amount = amount
        self.transactions.save(item)
        payment = self.transactions.get_by_id(payment_id) if payment_id else None
        if payment is not None:
            self._split(payment)

    def _update_payment(
        self, item: Transaction, change: VatChange, category: Category | None
    ) -> None:
        can_pay = (
            _is_counted(item)
            and item.amount < 0
            and category is not None
            and category.is_vat
        )
        if change.pays_vat_of is not None:
            if change.pays_vat_of and not can_pay:
                raise ValidationError("Only an expense for VAT can pay it.")
            self._cover(item, change.pays_vat_of)
        elif can_pay:
            # Its amount can be another one now.
            self._split(item)
        else:
            self._cover(item, [])

    def _cover(self, payment: Transaction, invoice_ids: Sequence[UUID]) -> None:
        """Let a payment cover the VAT of these invoices, and of no others."""
        for vat in self.vats.list_paid_by(payment.id):
            vat.payment_id = vat.paid_amount = None
        for invoice_id in invoice_ids:
            chosen = self.vats.get_by_id(invoice_id)
            if chosen is None:
                raise ValidationError("An invoice has no VAT.")
            if chosen.payment_id not in (None, payment.id):
                raise ValidationError("The VAT of an invoice is already paid.")
            chosen.payment_id = payment.id
            chosen.paid_amount = 0
        self.vats.flush()
        self._split(payment)

    def _split(self, payment: Transaction) -> None:
        """Split a payment between its invoices by their VAT, to the cent."""
        vats = self.vats.list_paid_by(payment.id)
        whole = sum(vat.amount for vat in vats)
        seen = given = 0
        for vat in vats:
            # Rounding the running total leaves no cent over at the end.
            seen += vat.amount
            until_here = (-payment.amount * seen * 2 + whole) // (2 * whole)
            vat.paid_amount = until_here - given
            given = until_here
        self.vats.flush()


def _is_counted(item: Transaction) -> bool:
    return not item.is_transfer and not item.is_tax_payment
