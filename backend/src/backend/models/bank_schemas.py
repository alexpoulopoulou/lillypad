"""Requests and responses about linking a bank."""

from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, Field

from backend.models.fields import AppText
from backend.models.schemas import Schema


class CustomerType(StrEnum):
    """The kind of customer that signs in at the bank."""

    PERSONAL = "personal"
    BUSINESS = "business"


class BankItem(Schema):
    """A bank that can be linked, with the kinds of customer it can sign in."""

    name: str
    country: str
    psu_types: list[str]


class NewBankLink(Schema):
    """The bank to link. The name is the one in the list of banks."""

    model_config = ConfigDict(extra="forbid")

    bank: Annotated[AppText, Field(min_length=1)]
    country: Annotated[str, Field(pattern="^[A-Z]{2}$")] = "GR"
    customer_type: CustomerType = CustomerType.PERSONAL


class BankLinkUrl(Schema):
    """Where the user signs in at the bank."""

    url: str


class AccountSync(Schema):
    """What a sync did for one account.

    Attributes:
        added: How many transactions are new.
        error: Why it failed. `None` if it worked.
    """

    account_id: UUID
    name: str
    added: int
    error: str | None


class BankToDisconnect(Schema):
    """The bank to stop reading. The name is the one of its accounts."""

    model_config = ConfigDict(extra="forbid")

    bank: AppText


class DisconnectedBank(Schema):
    """What happened to a bank that the app stopped reading.

    Attributes:
        is_open: If the access could not be ended at the bank. It ends by itself
            on the last day of the consent.
    """

    is_open: bool
