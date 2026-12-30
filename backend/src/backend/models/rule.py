"""Rules that put transactions in categories."""

from enum import StrEnum
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.account import Scope
from backend.models.base import Base
from backend.models.mixins import PrimaryKeyMixin


class RuleField(StrEnum):
    """Where a rule looks for its pattern."""

    ANY = "any"
    DESCRIPTION = "description"
    COUNTERPARTY = "counterparty"


class Rule(PrimaryKeyMixin, Base):
    """A rule: if the field contains the pattern, use the category.

    Attributes:
        priority: The rule with the lowest number is tried first.
        scope: The scope to set too. `None` leaves the scope as it is.
    """

    __tablename__ = "rule"
    __table_args__ = (
        CheckConstraint("trim(pattern) <> ''", name="pattern_is_not_empty"),
    )

    priority: Mapped[int]
    field: Mapped[RuleField] = mapped_column(default=RuleField.ANY)
    pattern: Mapped[str]
    category_id: Mapped[UUID] = mapped_column(ForeignKey("category.id"))
    scope: Mapped[Scope | None]
