"""Requests and responses about accounts."""

from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, Field

from backend.models.account import Scope
from backend.models.fields import AppText
from backend.models.schemas import Schema


class AccountInput(Schema):
    """The values of an account that the user chooses."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[AppText, Field(min_length=1)]
    scope: Scope


class AccountItem(Schema):
    """An account."""

    id: UUID
    name: str
    bank: str
    scope: Scope
