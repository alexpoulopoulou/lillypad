"""Manages the categories."""

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import (
    CategoryNameTakenError,
    CategoryNotFoundError,
    ValidationError,
)
from backend.models import Category, CategoryData, CategoryType
from backend.models.category_schemas import CategoryItem
from backend.repositories.budget_override import BudgetOverrideRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.transaction import TransactionRepository


@dataclass(frozen=True)
class ImportResult:
    """How many categories an import added and updated."""

    added: int
    updated: int


class CategoryService:
    """Manages the categories."""

    def __init__(
        self,
        session: Session,
        repository: CategoryRepository,
        transactions: TransactionRepository,
        rules: RuleRepository,
        overrides: BudgetOverrideRepository,
    ) -> None:
        self.session = session
        self.repository = repository
        self.transactions = transactions
        self.rules = rules
        self.overrides = overrides

    def list_all(self) -> list[CategoryItem]:
        """Return every category by name."""
        return [
            CategoryItem.model_validate(item) for item in self.repository.list_all()
        ]

    def add(self, data: CategoryData) -> CategoryItem:
        """Add a category.

        Raises:
            ValidationError: If the values don't fit the type.
            CategoryNameTakenError: If another category has the name.
        """
        return self._save(Category(), data)

    def change(self, category_id: UUID, data: CategoryData) -> CategoryItem:
        """Replace all the values of a category.

        Raises:
            CategoryNotFoundError: If the category does not exist.
            ValidationError: If the values don't fit the type.
            CategoryNameTakenError: If another category has the name.
        """
        return self._save(self._get(category_id), data)

    def delete(self, category_id: UUID) -> None:
        """Delete a category with its rules and budget overrides.

        Its transactions stay, and become uncategorised.

        Raises:
            CategoryNotFoundError: If the category does not exist.
        """
        category = self._get(category_id)
        self.transactions.remove_category(category_id)
        self.rules.delete_of_category(category_id)
        self.overrides.delete_of_category(category_id)
        self.repository.delete(category)
        self.session.commit()

    def import_categories(self, categories: Sequence[CategoryData]) -> ImportResult:
        """Add the categories, and update the ones that exist with the same name.

        Categories that are not in the import stay as they are.

        Raises:
            ValidationError: If a category is not valid, or is there twice.
                Nothing is saved.
        """
        names = [data.name for data in categories]
        for data in categories:
            _check(data)
            if names.count(data.name) > 1:
                raise ValidationError(f"{data.name} is there more than once.")

        existing = {category.name: category for category in self.repository.list_all()}
        for data in categories:
            category = existing.get(data.name) or Category()
            _fill(category, data)
            self.repository.add(category)
        self.session.commit()

        updated = len(existing.keys() & set(names))
        return ImportResult(added=len(names) - updated, updated=updated)

    def _get(self, category_id: UUID) -> Category:
        category = self.repository.get_by_id(category_id)
        if category is None:
            raise CategoryNotFoundError
        return category

    def _save(self, category: Category, data: CategoryData) -> CategoryItem:
        _check(data)
        for other in self.repository.list_all():
            is_same_name = other.name.casefold() == data.name.casefold()
            if is_same_name and other is not category:
                raise CategoryNameTakenError(data.name)
        _fill(category, data)
        self.repository.save(category)
        self.session.commit()
        return CategoryItem.model_validate(category)


def _fill(category: Category, data: CategoryData) -> None:
    for field, value in asdict(data).items():
        setattr(category, field, value)


def _check(data: CategoryData) -> None:
    """Check that a category has the fields of its type, and no others."""
    if data.type is CategoryType.INCOME:
        if data.monthly_budget is not None:
            raise ValidationError(f"{data.name}: income can't have a budget.")
        if data.income_source is None:
            raise ValidationError(f"{data.name}: income needs a source.")
        return
    if data.monthly_budget is None:
        raise ValidationError(f"{data.name}: an expense needs a budget.")
    if data.monthly_budget < 0:
        raise ValidationError(f"{data.name}: the budget can't be below zero.")
    if data.income_source is not None or data.is_taxable:
        raise ValidationError(f"{data.name}: only income has a source or tax.")
