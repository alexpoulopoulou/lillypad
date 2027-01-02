"""The response of the Balances screen."""

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from backend.models.account import Scope
from backend.models.schemas import AmountByScope, MonthInfo, Schema


class ConsentStatus(StrEnum):
    """If the bank must be linked again: not yet, soon, or now."""

    HEALTHY = "healthy"
    EXPIRING = "expiring"
    EXPIRED = "expired"


class ConsentInfo(Schema):
    """The consent to read an account, and when it expires."""

    status: ConsentStatus
    valid_until: datetime


class PaymentInfo(Schema):
    """An expense. The amount is below zero."""

    id: UUID
    booking_date: date
    amount: int
    description: str
    counterparty: str | None


class AccountCard(Schema):
    """An account with its latest balance.

    Attributes:
        balance: `None` before the first sync.
        share: The part of the total, where 1 is everything. `None` without a
            balance, or if the total is not above zero.
        change: The difference since the day before the month began. `None` if
            the balance of that day is not known.
        last_synced_at: When the last successful sync started.
        last_sync_error: Why the last sync failed. `None` if it worked.
        consent: `None` if the account is not linked to a bank.
        last_payments: The latest expenses, newest first.
    """

    account_id: UUID
    name: str
    bank: str
    scope: Scope
    balance: int | None
    share: float | None
    change: int | None
    last_synced_at: datetime | None
    last_sync_error: str | None
    consent: ConsentInfo | None
    last_payments: list[PaymentInfo]


class BalanceMonth(Schema):
    """The balance at the end of a month. `None` before the first sync."""

    month: MonthInfo
    amount: AmountByScope | None


class TaxShare(Schema):
    """The total balance, split into the parts for tax and VAT, and the rest."""

    set_aside: int
    vat: int
    yours_to_use: int


class BalancesOverview(Schema):
    """What Balances shows. The total is always the sum of the accounts.

    Attributes:
        cash: The cash that should be left, which is not in the total. Below zero
            if more was spent than taken out.
        history: The last 12 months. The running one has the balance of today.
    """

    total: int
    tax: TaxShare
    cash: int
    accounts: list[AccountCard]
    history: list[BalanceMonth]
