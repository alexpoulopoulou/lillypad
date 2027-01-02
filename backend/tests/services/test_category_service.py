from dataclasses import replace
from datetime import date

import pytest
from sqlalchemy.orm import Session

from backend.exceptions import ValidationError
from backend.models import (
    CategoryData,
    CategoryGroup,
    CategoryType,
    IncomeSource,
    Scope,
)
from backend.repositories.category import CategoryRepository
from backend.repositories.category_group import CategoryGroupRepository
from backend.repositories.invoice_vat import InvoiceVatRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.setting import SettingRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.category import CategoryService, ImportResult
from backend.services.settings import SettingsService

TODAY = date(2026, 3, 20)
FOOD = CategoryData("Food", CategoryType.VARIABLE, monthly_budget=100_00)
SALARY = CategoryData(
    "Salary", CategoryType.INCOME, is_taxable=True, income_source=IncomeSource.EMPLOYER
)


@pytest.fixture
def repository(session: Session) -> CategoryRepository:
    return CategoryRepository(session)


@pytest.fixture
def service(session: Session, repository: CategoryRepository) -> CategoryService:
    return CategoryService(
        session,
        repository,
        CategoryGroupRepository(session),
        TransactionRepository(session),
        RuleRepository(session),
        InvoiceVatRepository(session),
        SettingsService(session, SettingRepository(session)),
    )


def test_second_import_updates_the_categories(
    service: CategoryService, repository: CategoryRepository, session: Session
) -> None:
    assert service.import_categories([FOOD, SALARY], TODAY) == ImportResult(2, 0)
    ids = [category.id for category in repository.list_all()]
    # The file has no groups, so an import keeps them.
    repository.list_all()[0].group = CategoryGroup(name="Home")
    session.flush()
    changed = replace(FOOD, monthly_budget=1, default_scope=Scope.BUSINESS)

    assert service.import_categories([changed, SALARY], TODAY) == ImportResult(0, 2)
    # The service committed, so this undoes nothing.
    session.rollback()

    food, salary = repository.list_all()
    assert [food.id, salary.id] == ids
    assert food.group is not None
    assert (food.budget_in(TODAY), food.default_scope) == (1, Scope.BUSINESS)
    assert (salary.is_taxable, salary.budgets) == (True, [])


def test_category_that_is_not_in_the_import_stays(
    service: CategoryService, repository: CategoryRepository
) -> None:
    service.import_categories([FOOD], TODAY)
    service.import_categories([SALARY], TODAY)

    assert [category.name for category in repository.list_all()] == ["Food", "Salary"]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (FOOD, "more than once"),
        (replace(SALARY, monthly_budget=0), "can't have a budget"),
        (replace(SALARY, income_source=None), "needs a source"),
        (replace(FOOD, name="Rent", monthly_budget=None), "needs a budget"),
        (replace(FOOD, name="Rent", monthly_budget=-1), "below zero"),
        (replace(FOOD, name="Rent", is_taxable=True), "only income"),
    ],
)
def test_wrong_category_saves_nothing(
    service: CategoryService,
    repository: CategoryRepository,
    data: CategoryData,
    message: str,
) -> None:
    with pytest.raises(ValidationError, match=message):
        service.import_categories([FOOD, data], TODAY)

    assert repository.list_all() == []
