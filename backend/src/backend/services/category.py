"""Manages the categories."""

from collections.abc import Sequence
from dataclasses import asdict, dataclass

from sqlalchemy.orm import Session

from backend.exceptions import ValidationError
from backend.models import Category, CategoryData, CategoryType
from backend.repositories.category import CategoryRepository


@dataclass(frozen=True)
class ImportResult:
    """How many categories an import added and updated."""

    added: int
    updated: int


class CategoryService:
    """Manages the categories."""

    def __init__(self, session: Session, repository: CategoryRepository) -> None:
        self.session = session
        self.repository = repository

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
            for field, value in asdict(data).items():
                setattr(category, field, value)
            self.repository.add(category)
        self.session.commit()

        updated = len(existing.keys() & set(names))
        return ImportResult(added=len(names) - updated, updated=updated)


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
