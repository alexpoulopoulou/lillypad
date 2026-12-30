"""Requests and responses about categorisation rules."""

from uuid import UUID

from pydantic import ConfigDict

from backend.models.account import Scope
from backend.models.fields import AppText
from backend.models.rule import RuleField
from backend.models.schemas import Schema


class RuleInput(Schema):
    """All the values of a rule. Its place in the order is set separately."""

    model_config = ConfigDict(extra="forbid")

    field: RuleField = RuleField.ANY
    pattern: AppText
    category_id: UUID
    scope: Scope | None = None


class RuleItem(Schema):
    """A rule: if the field contains the pattern, use the category."""

    id: UUID
    field: RuleField
    pattern: str
    category_id: UUID
    scope: Scope | None


class RuleOrder(Schema):
    """The ID of every rule, in the order to try them."""

    model_config = ConfigDict(extra="forbid")

    rule_ids: list[UUID]


class RuleSuggestion(RuleInput):
    """A rule that would treat similar transactions the same.

    Attributes:
        match_count: How many uncategorised transactions it would match.
    """

    match_count: int


class RuleResult(Schema):
    """How many transactions got a category."""

    changed: int
