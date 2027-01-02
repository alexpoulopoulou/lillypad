"""Requests and responses about groups of categories."""

from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, Field

from backend.models.fields import AppText
from backend.models.schemas import Schema


class CategoryGroupInput(Schema):
    """All the values of a group."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[AppText, Field(min_length=1)]


class CategoryGroupItem(Schema):
    """A group of expense categories."""

    id: UUID
    name: str
