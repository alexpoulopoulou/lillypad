from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import Category, CategoryType, IncomeSource, Scope
from backend.repositories.category import CategoryRepository

EXPENSE = {"type": CategoryType.VARIABLE, "monthly_budget": 100_00}
INCOME = {"type": CategoryType.INCOME, "income_source": IncomeSource.EMPLOYER}


@pytest.mark.parametrize(
    "values",
    [
        EXPENSE,
        EXPENSE | {"type": CategoryType.FIXED, "monthly_budget": 0},
        EXPENSE | {"default_scope": Scope.BUSINESS},
        INCOME,
        INCOME | {"is_taxable": True},
    ],
)
def test_valid_category_is_saved(session: Session, values: dict[str, Any]) -> None:
    repository = CategoryRepository(session)
    category_id = repository.save(Category(name="Test", **values)).id
    session.expunge_all()

    saved = repository.get_by_id(category_id)

    assert saved is not None
    assert {name: getattr(saved, name) for name in values} == values


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        (INCOME | {"monthly_budget": 0}, "budget_is_for_expenses"),
        (EXPENSE | {"monthly_budget": None}, "budget_is_for_expenses"),
        (EXPENSE | {"monthly_budget": -1}, "budget_is_not_negative"),
        (EXPENSE | {"is_taxable": True}, "tax_is_for_income"),
        (EXPENSE | {"income_source": IncomeSource.OTHER}, "source_is_for_income"),
        (INCOME | {"income_source": None}, "source_is_for_income"),
    ],
)
def test_wrong_combination_is_refused(
    session: Session, values: dict[str, Any], constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=f"ck_category_{constraint}"):
        CategoryRepository(session).save(Category(name="Test", **values))


def test_name_is_unique(session: Session) -> None:
    repository = CategoryRepository(session)
    repository.save(Category(name="Test", **EXPENSE))

    with pytest.raises(IntegrityError, match="uq_category_name"):
        repository.save(Category(name="Test", **INCOME))
