import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import Category, CategoryType, Rule, RuleField
from backend.repositories.category import CategoryRepository
from backend.repositories.rule import RuleRepository


@pytest.fixture
def category(session: Session) -> Category:
    category = Category(name="Test", type=CategoryType.VARIABLE, monthly_budget=0)
    return CategoryRepository(session).save(category)


def test_rules_are_read_in_priority_order(session: Session, category: Category) -> None:
    repository = RuleRepository(session)
    for priority, pattern in [(2, "c"), (1, "a"), (3, "d"), (1, "b")]:
        rule = Rule(priority=priority, pattern=pattern, category_id=category.id)
        repository.save(rule)
    session.expunge_all()

    rules = repository.list_by_priority()

    assert [rule.pattern for rule in rules] == ["a", "b", "c", "d"]
    assert {rule.field for rule in rules} == {RuleField.ANY}


def test_empty_pattern_is_refused(session: Session, category: Category) -> None:
    # It would match every transaction.
    with pytest.raises(IntegrityError, match="ck_rule_pattern_is_not_empty"):
        RuleRepository(session).save(
            Rule(priority=1, pattern=" ", category_id=category.id)
        )
