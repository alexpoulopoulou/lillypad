"""Requests and responses about transactions."""

from datetime import date
from typing import ClassVar, Self
from uuid import UUID

from pydantic import ConfigDict, Field, model_validator

from backend.models.account import Scope
from backend.models.fields import Amount, AppDate, AppText
from backend.models.schemas import Schema


class ExportFilter(Schema):
    """Which transactions to export. Without a value, a filter is off."""

    first_day: AppDate | None = Field(None, alias="from")
    last_day: AppDate | None = Field(None, alias="to")
    scope: Scope | None = None

    @model_validator(mode="after")
    def _check_days(self) -> Self:
        if self.first_day and self.last_day and self.last_day < self.first_day:
            raise ValueError("The period ends before it starts.")
        return self


class TransactionFilter(ExportFilter):
    """Which transactions to list. Without a value, a filter is off.

    Attributes:
        uncategorised: Only the transactions that still need a category.
            Transfers and tax payments don't need one.
        offset: How many transactions to skip.
        limit: The size of the page.
    """

    account_id: UUID | None = None
    category_id: UUID | None = None
    uncategorised: bool = False
    offset: int = Field(0, ge=0, le=1_000_000)
    limit: int = Field(50, ge=1, le=200)

    @model_validator(mode="after")
    def _check_category(self) -> Self:
        if self.uncategorised and self.category_id:
            raise ValueError("Choose a category or uncategorised, and not both.")
        return self


class VatInfo(Schema):
    """The VAT inside an income.

    Attributes:
        paid_amount: What was paid of it. `None` until there is a payment.
    """

    amount: int
    payment_id: UUID | None
    paid_amount: int | None


class TransactionItem(Schema):
    """A transaction. The amount is below zero if the money went out.

    Attributes:
        is_cash: If it is a transfer from or to cash, such as a withdrawal.
        pays_vat_of: The income whose VAT this paid. Then it doesn't count as an
            expense itself, because that VAT already does.
    """

    id: UUID
    booking_date: date
    amount: int
    currency: str
    description: str
    counterparty: str | None
    account_id: UUID | None
    category_id: UUID | None
    scope: Scope
    note: str | None
    is_transfer: bool
    is_cash: bool
    is_tax_payment: bool
    is_manual: bool
    vat: VatInfo | None
    pays_vat_of: list[UUID]


class TransactionPage(Schema):
    """A page of transactions, newest first. The total counts every page."""

    items: list[TransactionItem]
    total: int


class VatChange(Schema):
    """The VAT of a transaction. Without a value, it stays as it is.

    Attributes:
        vat_amount: The VAT inside freelance income. `None` removes it.
        pays_vat_of: The income whose VAT this expense pays.
    """

    vat_amount: Amount | None = None
    pays_vat_of: list[UUID] | None = None


class TransactionChange(VatChange):
    """The fields to change. A field that is not in the request stays as it is.

    Attributes:
        booking_date: Only for a manual entry, like the next three. This is the
            data that a bank gives.
        category_id: `None` makes the transaction uncategorised.
        is_cash: Only for a transfer of an account.
    """

    model_config = ConfigDict(extra="forbid")
    can_be_empty: ClassVar[set[str]] = {
        "category_id",
        "note",
        "counterparty",
        "vat_amount",
    }
    bank_fields: ClassVar[set[str]] = {
        "booking_date",
        "amount",
        "description",
        "counterparty",
    }

    booking_date: AppDate | None = None
    amount: Amount | None = None
    description: AppText | None = None
    counterparty: AppText | None = None
    category_id: UUID | None = None
    scope: Scope | None = None
    note: AppText | None = None
    is_transfer: bool | None = None
    is_cash: bool | None = None
    is_tax_payment: bool | None = None

    @model_validator(mode="after")
    def _refuse_empty_values(self) -> Self:
        for name in self.model_fields_set - self.can_be_empty:
            if getattr(self, name) is None:
                raise ValueError(f"{name} can't be empty.")
        return self


class NewTransaction(VatChange):
    """A manual entry, for cash or anything that the banks don't report.

    Attributes:
        scope: Without one, it is the default scope of the category, or else the
            scope of the account.
    """

    model_config = ConfigDict(extra="forbid")

    booking_date: AppDate
    amount: Amount
    description: AppText = ""
    counterparty: AppText | None = None
    account_id: UUID | None = None
    category_id: UUID | None = None
    scope: Scope | None = None
    note: AppText | None = None
    is_transfer: bool = False
    is_tax_payment: bool = False
