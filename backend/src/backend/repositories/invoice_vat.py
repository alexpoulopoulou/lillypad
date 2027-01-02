"""Queries on the VAT of invoices."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload

from backend.models import InvoiceVat, Transaction
from backend.repositories.base import BaseRepository


class InvoiceVatRepository(BaseRepository[InvoiceVat]):
    """Repository of the VAT of invoices."""

    model = InvoiceVat

    def list_paid_by(self, payment_id: UUID) -> Sequence[InvoiceVat]:
        """Return the VAT that a payment covers."""
        statement = (
            select(InvoiceVat)
            .where(InvoiceVat.payment_id == payment_id)
            .order_by(InvoiceVat.transaction_id)
        )
        return self.session.scalars(statement).all()

    def list_all_invoices(self) -> Sequence[Transaction]:
        """Return every income with VAT, with its category."""
        statement = (
            select(Transaction)
            .join(InvoiceVat, InvoiceVat.transaction_id == Transaction.id)
            .options(joinedload(Transaction.category))
        )
        return self.session.scalars(statement).all()

    def list_invoices(self, payment_id: UUID | None) -> Sequence[Transaction]:
        """Return the income with VAT that is not paid yet, newest first.

        Args:
            payment_id: A payment, to get the income that it covers too.
        """
        statement = (
            select(Transaction)
            .join(InvoiceVat, InvoiceVat.transaction_id == Transaction.id)
            .where(
                or_(
                    InvoiceVat.payment_id.is_(None), InvoiceVat.payment_id == payment_id
                )
            )
            .order_by(Transaction.booking_date.desc(), Transaction.id.desc())
        )
        return self.session.scalars(statement).all()

    def is_category_used(self, category_id: UUID) -> bool:
        """Tell if the VAT of any invoice counts in a category."""
        statement = select(InvoiceVat.transaction_id).where(
            InvoiceVat.category_id == category_id
        )
        return self.session.scalar(statement.limit(1)) is not None
