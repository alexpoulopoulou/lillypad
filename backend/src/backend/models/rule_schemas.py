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


class TransactionToRemember(Schema):
    """The transaction whose category similar ones should get."""

    model_config = ConfigDict(extra="forbid")

    transaction_id: UUID


class RuleTarget(Schema):
    """What a rule gives to the transactions that it matches."""

    category_id: UUID
    scope: Scope | None


class PreviousScope(Schema):
    """The scope of a transaction before a rule gave it a category."""

    transaction_id: UUID
    scope: Scope


class RuleUndo(Schema):
    """Everything that it takes to undo a remembered category.

    Attributes:
        previous: What the rule gave before. `None` if the rule is new.
        transactions: The ones that got their category from it.
    """

    rule_id: UUID
    previous: RuleTarget | None
    transactions: list[PreviousScope]


class RuleMemory(Schema):
    """What was remembered.

    Attributes:
        rule: The rule that similar transactions match from now on. `None` if
            the transaction has no text to recognise others by.
        undo: `None` if nothing changed, because there was such a rule already.
    """

    rule: RuleItem | None
    undo: RuleUndo | None
