"""Manages the rules, and puts transactions in categories with them."""

from collections.abc import Iterable, Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import RuleNotFoundError, ValidationError
from backend.models import Rule, Transaction
from backend.models.rule_schemas import RuleInput, RuleItem
from backend.repositories.category import CategoryRepository
from backend.repositories.rule import RuleRepository
from backend.services.matching import is_match, simplify


class RuleService:
    """Manages the rules, and puts transactions in categories with them."""

    def __init__(
        self, session: Session, rules: RuleRepository, categories: CategoryRepository
    ) -> None:
        self.session = session
        self.rules = rules
        self.categories = categories

    def list_all(self) -> list[RuleItem]:
        """Return every rule, in the order to try them."""
        return [RuleItem.model_validate(rule) for rule in self.rules.list_by_priority()]

    def add(self, values: RuleInput) -> RuleItem:
        """Add a rule at the end of the order.

        Raises:
            ValidationError: If the pattern is empty, or the category does not
                exist.
        """
        rules = self.rules.list_by_priority()
        return self._save(Rule(priority=rules[-1].priority + 1 if rules else 1), values)

    def change(self, rule_id: UUID, values: RuleInput) -> RuleItem:
        """Replace all the values of a rule, but not its place in the order.

        Raises:
            RuleNotFoundError: If the rule does not exist.
            ValidationError: If the pattern is empty, or the category does not
                exist.
        """
        return self._save(self._get(rule_id), values)

    def delete(self, rule_id: UUID) -> None:
        """Delete a rule. Transactions keep the category it gave them.

        Raises:
            RuleNotFoundError: If the rule does not exist.
        """
        self.rules.delete(self._get(rule_id))
        self.session.commit()

    def reorder(self, rule_ids: Sequence[UUID]) -> list[RuleItem]:
        """Set the order of the rules.

        Raises:
            ValidationError: If it doesn't have every rule exactly once.
        """
        rules = {rule.id: rule for rule in self.rules.list_by_priority()}
        if len(rule_ids) != len(rules) or set(rule_ids) != rules.keys():
            raise ValidationError("The order must have every rule exactly once.")
        for priority, rule_id in enumerate(rule_ids, start=1):
            rules[rule_id].priority = priority
        self.session.commit()
        return self.list_all()

    def apply_all(self, items: Iterable[Transaction]) -> int:
        """Give each transaction the category of the first rule that matches.

        Returns:
            How many transactions got a category.
        """
        return self._apply(self.rules.list_by_priority(), items)

    def _get(self, rule_id: UUID) -> Rule:
        rule = self.rules.get_by_id(rule_id)
        if rule is None:
            raise RuleNotFoundError
        return rule

    def _save(self, rule: Rule, values: RuleInput) -> RuleItem:
        # Without any letter to compare, it would match every transaction.
        if not simplify(values.pattern):
            raise ValidationError("The pattern can't be empty.")
        if self.categories.get_by_id(values.category_id) is None:
            raise ValidationError("The category does not exist.")
        for name, value in values.model_dump().items():
            setattr(rule, name, value)
        self.rules.save(rule)
        self.session.commit()
        return RuleItem.model_validate(rule)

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
