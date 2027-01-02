"""The VAT inside the income of an invoice."""

from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base
from backend.models.category import Category
from backend.models.fields import Cents


class InvoiceVat(Base):
    """The VAT inside the income of an invoice, which is not earned.

    It counts as an expense of the day of the income. What is paid to the tax
    office is often less, because VAT on own costs is taken off. So the paid
    amount replaces it once it is known.

    Attributes:
        transaction_id: The income.
        category_id: The category that the expense counts in.
        amount: The VAT on the invoice.
        payment_id: The transaction that paid it. `None` until then.
        paid_amount: The part of that payment for this invoice.
    """

    __tablename__ = "invoice_vat"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_is_above_zero"),
        CheckConstraint(
            "(payment_id IS NULL) = (paid_amount IS NULL)", name="paid_has_an_amount"
        ),
    )

    transaction_id: Mapped[UUID] = mapped_column(
        ForeignKey("transaction.id", ondelete="CASCADE"), primary_key=True
    )
    category_id: Mapped[UUID] = mapped_column(ForeignKey("category.id"))
    amount: Mapped[Cents]
    payment_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("transaction.id"), index=True
    )
    paid_amount: Mapped[Cents | None]

    category: Mapped[Category] = relationship(lazy="selectin")

    @property
    def expense(self) -> int:
        """What counts as the expense: the paid amount, or the VAT until then."""
        return self.amount if self.paid_amount is None else self.paid_amount
