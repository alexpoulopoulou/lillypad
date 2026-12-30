import pytest
from factories import (
    make_account,
    make_bank_transaction,
    make_expense_category,
    save,
)
from sqlalchemy.orm import Session

from backend.models import Account, Category, Rule, RuleField, Scope, Transaction
from backend.repositories.category import CategoryRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.rule import RuleService


@pytest.fixture
def service(session: Session) -> RuleService:
    return RuleService(
        session,
        RuleRepository(session),
        CategoryRepository(session),
        TransactionRepository(session),
    )


@pytest.fixture
def account(session: Session) -> Account:
    account = make_account()
    save(session, account)
    return account


@pytest.fixture
def food(session: Session) -> Category:
    food = make_expense_category("Food")
    save(session, food)
    return food


@pytest.fixture
def fun(session: Session) -> Category:
    fun = make_expense_category("Fun")
    save(session, fun)
    return fun


@pytest.fixture
def item(session: Session, account: Account) -> Transaction:
    item = make_bank_transaction(account, -5_00)
    item.description, item.counterparty = "Card 12", "Corner Shop"
    save(session, item)
    return item


def add_rule(
    session: Session,
    category: Category,
    pattern: str = "shop",
    priority: int = 1,
    field: RuleField = RuleField.ANY,
    scope: Scope | None = None,
) -> None:
    rule = Rule(
        priority=priority,
        pattern=pattern,
        category_id=category.id,
        field=field,
        scope=scope,
    )
    save(session, rule)


def test_first_match_by_priority_wins(
    service: RuleService,
    session: Session,
    item: Transaction,
    food: Category,
    fun: Category,
) -> None:
    add_rule(session, fun, "corner", priority=3)
    add_rule(session, food, "SHOP", priority=2)
    add_rule(session, fun, "cinema", priority=1)

    assert service.apply_all([item]) == 1
    # The service committed, so this undoes nothing.
    session.rollback()

    assert item.category_id == food.id
    assert item.scope is Scope.PRIVATE
    # A rule is not a choice by hand.
    assert item.hand_set_fields == []


def test_rule_looks_in_its_field_only(
    service: RuleService, session: Session, item: Transaction, food: Category
) -> None:
    add_rule(session, food, field=RuleField.DESCRIPTION)
    assert service.apply_all([item]) == 0

    add_rule(session, food, field=RuleField.COUNTERPARTY)
    assert service.apply_all([item]) == 1


@pytest.mark.parametrize(
    ("of_rule", "of_category", "expected"),
    [
        (None, None, Scope.PRIVATE),
        (Scope.BUSINESS, None, Scope.BUSINESS),
        (None, Scope.BUSINESS, Scope.BUSINESS),
        (Scope.PRIVATE, Scope.BUSINESS, Scope.PRIVATE),
    ],
)
def test_scope(
    service: RuleService,
    session: Session,
    item: Transaction,
    food: Category,
    of_rule: Scope | None,
    of_category: Scope | None,
    expected: Scope,
) -> None:
    food.default_scope = of_category
    add_rule(session, food, scope=of_rule)

    service.apply_all([item])

    assert item.scope is expected


def test_scope_set_by_hand_stays(
    service: RuleService, session: Session, item: Transaction, food: Category
) -> None:
    item.hand_set_fields = ["scope"]
    add_rule(session, food, scope=Scope.BUSINESS)

    assert service.apply_all([item]) == 1

    assert (item.category_id, item.scope) == (food.id, Scope.PRIVATE)


def test_existing_category_stays(
    service: RuleService,
    session: Session,
    item: Transaction,
    food: Category,
    fun: Category,
) -> None:
    item.category_id = fun.id
    add_rule(session, food)

    assert service.apply_all([item]) == 0
    assert item.category_id == fun.id


@pytest.mark.parametrize(
    "values",
    [
        {"hand_set_fields": ["category_id"]},
        {"is_transfer": True},
        {"is_tax_payment": True},
    ],
)
def test_no_category_is_given(
    service: RuleService,
    session: Session,
    item: Transaction,
    food: Category,
    values: dict[str, object],
) -> None:
    for name, value in values.items():
        setattr(item, name, value)
    add_rule(session, food)

    assert service.apply_all([item]) == 0
    assert item.category_id is None
