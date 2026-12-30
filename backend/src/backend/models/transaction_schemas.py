"""Requests and responses about transactions."""

from datetime import date
from typing import Self
from uuid import UUID

from pydantic import Field, model_validator

from backend.models.account import Scope
from backend.models.fields import AppDate
from backend.models.schemas import Schema


class TransactionFilter(Schema):
    """Which transactions to list. Without a value, a filter is off.

    Attributes:
        uncategorised: Only the transactions that still need a category.
            Transfers and tax payments don't need one.
        offset: How many transactions to skip.
        limit: The size of the page.
    """

    first_day: AppDate | None = Field(None, alias="from")
    last_day: AppDate | None = Field(None, alias="to")
    account_id: UUID | None = None
    category_id: UUID | None = None
    scope: Scope | None = None
    uncategorised: bool = False
    offset: int = Field(0, ge=0, le=1_000_000)
    limit: int = Field(50, ge=1, le=200)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.first_day and self.last_day and self.last_day < self.first_day:
            raise ValueError("The period ends before it starts.")
        if self.uncategorised and self.category_id:
            raise ValueError("Choose a category or uncategorised, and not both.")
        return self


class TransactionItem(Schema):
    """A transaction. The amount is below zero if the money went out."""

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
    is_tax_payment: bool
    is_manual: bool


class TransactionPage(Schema):
    """A page of transactions, newest first. The total counts every page."""

    items: list[TransactionItem]
    total: int
