"""The parts of the answers of Enable Banking that the app uses."""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict


class BankData(BaseModel):
    """Base of the answers. Its errors never hold the data of the bank."""

    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)


class Bank(BankData):
    """A bank that can be linked.

    Attributes:
        psu_types: The kinds of customer it can sign in: personal, business.
        maximum_consent_validity: How long a consent can last, in seconds.
    """

    name: str
    country: str
    psu_types: list[str]
    maximum_consent_validity: int


class BankList(BankData):
    """The banks of a country."""

    aspsps: list[Bank]


class AuthorizationData(BankData):
    """Where the user signs in at the bank."""

    url: str


class AccountNumber(BankData):
    """The number of an account."""

    iban: str | None = None


class AccountData(BankData):
    """An account that the user shared. It also has the name of its holder.

    Attributes:
        uid: The ID to read it with. `None` if it can't be read.
        details: The name that the user or the bank gave to the account.
        product: What the bank calls this kind of account.
        usage: ORGA for a business account, and PRIV for a private one.
    """

    uid: UUID | None = None
    identification_hash: str
    currency: str
    account_id: AccountNumber | None = None
    details: str | None = None
    product: str | None = None
    usage: str | None = None


class ConsentBank(BankData):
    """The bank of a consent."""

    name: str


class ConsentAccess(BankData):
    """What a consent allows."""

    valid_until: AwareDatetime


class ConsentData(BankData):
    """The consent that the user gave at the bank."""

    session_id: str
    accounts: list[AccountData]
    aspsp: ConsentBank
    psu_type: str
    access: ConsentAccess


class Money(BankData):
    """An amount, such as 1.23, with the code of its currency."""

    currency: str
    amount: Decimal

    @property
    def cents(self) -> int:
        """The amount in cents."""
        return int((self.amount * 100).quantize(Decimal(1), ROUND_HALF_UP))


class Balance(BankData):
    """One of the balances of an account."""

    balance_amount: Money
    balance_type: str


class BalanceList(BankData):
    """The balances of an account."""

    balances: list[Balance]


class Party(BankData):
    """The person or company on one side of a transaction."""

    name: str | None = None


class TransactionCode(BankData):
    """What kind of transaction the bank says it is.

    Attributes:
        sub_code: A more exact kind, such as CashWithdrawal.
    """

    description: str | None = None
    code: str | None = None
    sub_code: str | None = None


class TransactionData(BankData):
    """A transaction as the bank gives it. The amount has no sign.

    Attributes:
        entry_reference: The ID that stays the same each time. There is also a
            `transaction_id`, but that one can change.
        merchant_category_code: The kind of shop, such as 6011 for an ATM.
    """

    entry_reference: str | None = None
    transaction_amount: Money
    credit_debit_indicator: Literal["CRDT", "DBIT"]
    status: str
    booking_date: date | None = None
    value_date: date | None = None
    transaction_date: date | None = None
    creditor: Party | None = None
    debtor: Party | None = None
    remittance_information: list[str] | None = None
    bank_transaction_code: TransactionCode | None = None
    merchant_category_code: str | None = None


class TransactionPageData(BankData):
    """A page of transactions, and the key of the next one."""

    transactions: list[TransactionData]
    continuation_key: str | None = None


@dataclass(frozen=True)
class BankTransaction:
    """A booked transaction, in the form that the app uses.

    Attributes:
        reference: The ID that the bank gives, if it gives one.
        amount: The amount in cents. Below zero if the money went out.
        is_withdrawal: If it was taken out as cash.
    """

    reference: str | None
    booking_date: date
    amount: int
    description: str
    counterparty: str | None
    is_withdrawal: bool = False
