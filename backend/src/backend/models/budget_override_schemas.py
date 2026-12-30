"""Requests and responses about budget overrides."""

from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, Field

from backend.models.fields import Amount
from backend.models.schemas import Schema


class BudgetOverrideInput(Schema):
    """The budget of one month, in cents."""

    model_config = ConfigDict(extra="forbid")

    amount: Annotated[Amount, Field(ge=0)]


class BudgetOverrideItem(Schema):
    """The budget of a category in one month, in place of its usual budget.

    Attributes:
        month: The number of the calendar month that the month is named after.
    """

    category_id: UUID
    year: int
    month: int
    amount: int
