"""Manages the rules, and puts transactions in categories with them."""

from collections.abc import Iterable, Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import (
    RuleNotFoundError,
    TransactionNotFoundError,
    ValidationError,
)
from backend.models import Rule, RuleField, Transaction
from backend.models.rule_schemas import (
    PreviousScope,
    RuleInput,
    RuleItem,
    RuleMemory,
    RuleTarget,
    RuleUndo,
)
from backend.repositories.category import CategoryRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.matching import is_match, simplify, suggest_pattern


class RuleService:
    """Manages the rules, and puts transactions in categories with them."""

    def __init__(
        self,
        session: Session,
        rules: RuleRepository,
        categories: CategoryRepository,
        transactions: TransactionRepository,
    ) -> None:
        self.session = session
        self.rules = rules
        self.categories = categories
        self.transactions = transactions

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

    def remember(self, transaction_id: UUID) -> RuleMemory:
        """Give similar transactions the category of this one from now on.

        The ones that are already there get it too, if they have none. A rule
        for the same text changes, so two rules never contradict each other. A
        rule for a part of the text stays, but the new one is tried before it.

        Raises:
            TransactionNotFoundError: If the transaction does not exist.
            ValidationError: If it has no category, or isn't an expense or
                income from a bank.
        """
        item = self.transactions.get_by_id(transaction_id)
        if item is None:
            raise TransactionNotFoundError
        if item.category_id is None:
            raise ValidationError("Choose a category for the transaction first.")
        if item.is_manual or item.is_transfer or item.is_tax_payment:
            raise ValidationError("Only expenses and income from a bank have rules.")
        self._check_category(item.category_id)

        rules = list(self.rules.list_by_priority())
        first = _find(rules, item)
        if first is not None and first.category_id == item.category_id:
            return RuleMemory(rule=RuleItem.model_validate(first), undo=None)
        recognised = _recognise(item)
        if recognised is None:
            return RuleMemory(rule=None, undo=None)
        field, pattern = recognised

        rule = _find_same(rules, field, pattern)
        previous = None if rule is None else RuleTarget.model_validate(rule)
        if rule is None:
            rule = Rule(field=field, pattern=pattern)
            rules.append(rule)
        if first is not None and first is not rule:
            rules.remove(rule)
            rules.insert(rules.index(first), rule)
        for priority, other in enumerate(rules, start=1):
            other.priority = priority
        rule.category_id = item.category_id
        rule.scope = item.scope if "scope" in item.hand_set_fields else None
        self.rules.save(rule)

        waiting = self.transactions.list_uncategorised()
        scopes = {other.id: other.scope for other in waiting}
        changed = self._apply([rule], waiting)
        return RuleMemory(
            rule=RuleItem.model_validate(rule),
            undo=RuleUndo(
                rule_id=rule.id,
                previous=previous,
                transactions=[
                    PreviousScope(transaction_id=other.id, scope=scopes[other.id])
                    for other in changed
                ],
            ),
        )

    def forget(self, undo: RuleUndo) -> None:
        """Undo `remember`. The transaction itself keeps its category.

        So do the ones that somebody changed in the meantime.

        Raises:
            RuleNotFoundError: If the rule does not exist.
            ValidationError: If the previous category does not exist.
        """
        rule = self._get(undo.rule_id)
        for changed in undo.transactions:
            item = self.transactions.get_by_id(changed.transaction_id)
            if (
                item is None
                or item.category_id != rule.category_id
                or "category_id" in item.hand_set_fields
            ):
                continue
            item.category_id = None
            if "scope" not in item.hand_set_fields:
                item.scope = changed.scope
        if undo.previous is None:
            self.rules.delete(rule)
        else:
            self._check_category(undo.previous.category_id)
            rule.category_id = undo.previous.category_id
            rule.scope = undo.previous.scope
        self.session.commit()

    def apply_all(self, items: Iterable[Transaction]) -> int:
        """Give each transaction the category of the first rule that matches.

        Returns:
            How many transactions got a category.
        """
        return len(self._apply(self.rules.list_by_priority(), items))

    def _get(self, rule_id: UUID) -> Rule:
        rule = self.rules.get_by_id(rule_id)
        if rule is None:
            raise RuleNotFoundError
        return rule

    def _save(self, rule: Rule, values: RuleInput) -> RuleItem:
        # Without any letter to compare, it would match every transaction.
        if not simplify(values.pattern):
            raise ValidationError("The pattern can't be empty.")
        self._check_category(values.category_id)
        for name, value in values.model_dump().items():
            setattr(rule, name, value)
        self.rules.save(rule)
        self.session.commit()
        return RuleItem.model_validate(rule)

    def _check_category(self, category_id: UUID) -> None:
        category = self.categories.get_by_id(category_id)
        if category is None:
            raise ValidationError("The category does not exist.")
        if category.is_vat:
            # A rule doesn't know the invoices, so the VAT would count twice.
            raise ValidationError("Choose the invoices of each VAT payment by hand.")

    def _apply(
        self, rules: Sequence[Rule], items: Iterable[Transaction]
    ) -> list[Transaction]:
        default_scopes = {
            category.id: category.default_scope
            for category in self.categories.list_all()
        }
        changed: list[Transaction] = []
        for item in items:
            rule = _find(rules, item) if _needs_category(item) else None
            if rule is None:
                continue
            item.category_id = rule.category_id
            scope = rule.scope or default_scopes[rule.category_id]
            if scope is not None and "scope" not in item.hand_set_fields:
                item.scope = scope
            changed.append(item)
        self.session.commit()
        return changed


def _find(rules: Sequence[Rule], item: Transaction) -> Rule | None:
    """Return the first rule that matches, or `None`."""
    matches = (rule for rule in rules if is_match(rule.pattern, rule.field, item))
    return next(matches, None)


def _find_same(rules: Sequence[Rule], field: RuleField, pattern: str) -> Rule | None:
    """Return the rule that looks for the same text, or `None`."""
    for rule in rules:
        is_same_text = simplify(rule.pattern) == simplify(pattern)
        if is_same_text and rule.field in (field, RuleField.ANY):
            return rule
    return None


def _recognise(item: Transaction) -> tuple[RuleField, str] | None:
    """Return the text that similar transactions have, and where to look for it."""
    # The name of the other side says more than the description.
    for field, text in (
        (RuleField.COUNTERPARTY, item.counterparty),
        (RuleField.DESCRIPTION, item.description),
    ):
        pattern = suggest_pattern(text or "")
        if pattern is not None and is_match(pattern, field, item):
            return field, pattern
    return None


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
