"""Puts transactions in categories with rules."""

from collections.abc import Iterable, Sequence

from sqlalchemy.orm import Session

from backend.models import Rule, Transaction
from backend.repositories.category import CategoryRepository
from backend.repositories.rule import RuleRepository
from backend.services.matching import is_match


class RuleService:
    """Puts transactions in categories with rules."""

    def __init__(
        self, session: Session, rules: RuleRepository, categories: CategoryRepository
    ) -> None:
        self.session = session
        self.rules = rules
        self.categories = categories

    def apply_all(self, items: Iterable[Transaction]) -> int:
        """Give each transaction the category of the first rule that matches.

        Returns:
            How many transactions got a category.
        """
        return self._apply(self.rules.list_by_priority(), items)

    def _apply(self, rules: Sequence[Rule], items: Iterable[Transaction]) -> int:
        default_scopes = {
            category.id: category.default_scope
            for category in self.categories.list_all()
        }
        changed = 0
        for item in items:
            rule = _find(rules, item) if _needs_category(item) else None
            if rule is None:
                continue
            item.category_id = rule.category_id
            scope = rule.scope or default_scopes[rule.category_id]
            if scope is not None and "scope" not in item.hand_set_fields:
                item.scope = scope
            changed += 1
        self.session.commit()
        return changed


def _find(rules: Sequence[Rule], item: Transaction) -> Rule | None:
    """Return the first rule that matches, or `None`."""
    matches = (rule for rule in rules if is_match(rule.pattern, rule.field, item))
    return next(matches, None)


def _needs_category(item: Transaction) -> bool:
    """Tell if a rule may give a category.

    A category that is already there stays, and so does the choice to have none.
    Transfers and tax payments don't need a category.
    """
    return (
        item.category_id is None
        and "category_id" not in item.hand_set_fields
        and not item.is_transfer
        and not item.is_tax_payment
    )
