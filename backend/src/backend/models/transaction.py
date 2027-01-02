"""Transactions, from a bank or added by hand."""

from datetime import date
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.account import Scope
from backend.models.base import Base
from backend.models.category import Category
from backend.models.fields import Cents
from backend.models.invoice_vat import InvoiceVat
from backend.models.mixins import PrimaryKeyMixin


class Transaction(PrimaryKeyMixin, Base):
    """Money that came in or went out.

    Attributes:
        account_id: The account. `None` only for a manual entry, such as cash.
        bank_transaction_id: The ID that the bank gives, or a made one if it
            gives none. `None` for a manual entry.
        amount: Below zero if the money went out.
        category_id: `None` while the transaction is uncategorised.
        category: The category itself. A query must load it explicitly, so a list
            of transactions never causes a query for each one.
        scope: The scope of the account, unless another one is set.
        is_transfer: If the money moved between two own accounts, or was taken
            out as cash.
        is_cash: If the other side of the transfer is cash, such as a withdrawal.
        transfer_pair_id: The other side of the transfer, if it is known.
        is_tax_payment: If the money was paid to the tax office.
        is_manual: If the transaction was added by hand.
        hand_set_fields: The names of the fields that were set by hand. Rules,
            transfer detection and syncs must not change them.
        vat: The VAT inside the income, if there is any.
        covered_vat: The VAT of invoices that this payment covers.
    """

    __tablename__ = "transaction"
    __table_args__ = (
        UniqueConstraint("account_id", "bank_transaction_id"),
        CheckConstraint(
            "is_manual OR (account_id IS NOT NULL AND bank_transaction_id IS NOT NULL)",
            name="bank_entry_has_ids",
        ),
        CheckConstraint(
            "NOT is_manual OR bank_transaction_id IS NULL",
            name="manual_entry_has_no_bank_id",
        ),
        CheckConstraint(
            "is_transfer OR transfer_pair_id IS NULL", name="only_transfers_have_a_pair"
        ),
        CheckConstraint(
            "NOT is_cash OR (is_transfer AND account_id IS NOT NULL"
            " AND transfer_pair_id IS NULL)",
            name="cash_is_a_transfer_of_an_account",
        ),
        CheckConstraint("transfer_pair_id <> id", name="pair_is_another_transaction"),
    )

    account_id: Mapped[UUID | None] = mapped_column(ForeignKey("account.id"))
    bank_transaction_id: Mapped[str | None]
    booking_date: Mapped[date] = mapped_column(index=True)
    amount: Mapped[Cents]
    currency: Mapped[str] = mapped_column(String(3), default="EUR")
    description: Mapped[str] = mapped_column(default="")
    counterparty: Mapped[str | None]
    category_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("category.id"), index=True
    )
    scope: Mapped[Scope]
    note: Mapped[str | None]
    is_transfer: Mapped[bool] = mapped_column(default=False)
    is_cash: Mapped[bool] = mapped_column(default=False, server_default="false")
    transfer_pair_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("transaction.id", ondelete="SET NULL"), unique=True
    )
    is_tax_payment: Mapped[bool] = mapped_column(default=False)
    is_manual: Mapped[bool] = mapped_column(default=False)
    hand_set_fields: Mapped[list[str]] = mapped_column(
        ARRAY(Text), default=list, server_default="{}"
    )

    category: Mapped[Category | None] = relationship(lazy="raise")
    vat: Mapped[InvoiceVat | None] = relationship(
        foreign_keys=InvoiceVat.transaction_id,
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    covered_vat: Mapped[list[InvoiceVat]] = relationship(
        foreign_keys=InvoiceVat.payment_id, viewonly=True, lazy="selectin"
    )

    @property
    def pays_vat_of(self) -> list[UUID]:
        """Return the IDs of the invoices whose VAT this paid."""
        return [vat.transaction_id for vat in self.covered_vat]
