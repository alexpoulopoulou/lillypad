from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import BudgetOverride, Category, CategoryType
from backend.repositories.budget_override import BudgetOverrideRepository
from backend.repositories.category import CategoryRepository

JANUARY = date(2026, 1, 1)


@pytest.fixture
def repository(session: Session) -> BudgetOverrideRepository:
    return BudgetOverrideRepository(session)


@pytest.fixture
def category(session: Session) -> Category:
    category = Category(name="Test", type=CategoryType.VARIABLE, monthly_budget=100_00)
    return CategoryRepository(session).save(category)


def test_override_can_be_saved_and_read_back(
    repository: BudgetOverrideRepository, category: Category, session: Session
) -> None:
    override = BudgetOverride(category_id=category.id, month=JANUARY, amount=50_00)
    override_id = repository.save(override).id
    session.expunge_all()

    saved = repository.get_by_id(override_id)

    assert saved is not None
    assert (saved.month, saved.amount) == (JANUARY, 50_00)


def test_one_override_per_category_and_month(
    repository: BudgetOverrideRepository, category: Category
) -> None:
    repository.save(BudgetOverride(category_id=category.id, month=JANUARY, amount=1))

    with pytest.raises(IntegrityError, match="uq_budget_override_category_id_month"):
        repository.save(
            BudgetOverride(category_id=category.id, month=JANUARY, amount=2)
        )


@pytest.mark.parametrize(
    ("month", "amount", "constraint"),
    [
        (date(2026, 1, 10), 1, "month_is_a_first_day"),
        (JANUARY, -1, "amount_is_not_negative"),
    ],
)
def test_wrong_value_is_refused(
    repository: BudgetOverrideRepository,
    category: Category,
    month: date,
    amount: int,
    constraint: str,
) -> None:
    with pytest.raises(IntegrityError, match=f"ck_budget_override_{constraint}"):
        repository.save(
            BudgetOverride(category_id=category.id, month=month, amount=amount)
        )
