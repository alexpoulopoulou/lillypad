"""Manages the categories."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import (
    CategoryGroupNotFoundError,
    CategoryNameTakenError,
    CategoryNotFoundError,
    ValidationError,
    VatCategoryInUseError,
)
from backend.models import (
    Category,
    CategoryData,
    CategoryType,
    MonthBudget,
    Transaction,
)
from backend.models.category_schemas import CategoryItem, PlannedVat
from backend.repositories.category import CategoryRepository
from backend.repositories.category_group import CategoryGroupRepository
from backend.repositories.invoice_vat import InvoiceVatRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.metrics.budget import planned_vat
from backend.services.metrics.months import Month
from backend.services.settings import SettingsService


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
        groups: CategoryGroupRepository,
        transactions: TransactionRepository,
        rules: RuleRepository,
        vats: InvoiceVatRepository,
        settings: SettingsService,
    ) -> None:
        self.session = session
        self.repository = repository
        self.groups = groups
        self.transactions = transactions
        self.rules = rules
        self.vats = vats
        self.settings = settings

    def list_all(self) -> list[CategoryItem]:
        """Return every category by name."""
        return [
            CategoryItem.model_validate(item) for item in self.repository.list_all()
        ]

    def list_planned_vat(self) -> list[PlannedVat]:
        """Return the VAT of the invoices of each month, oldest month first."""
        start_day = self.settings.get().month_start_day
        invoices: defaultdict[date, list[Transaction]] = defaultdict(list)
        for item in self.vats.list_all_invoices():
            month = Month.containing(item.booking_date, start_day).calendar_month
            invoices[month].append(item)
        return [
            PlannedVat(category_id=category_id, month=month, amount=amount)
            for month, items in sorted(invoices.items())
            for category_id, amount in planned_vat(items).items()
        ]

    def add(self, data: CategoryData, today: date) -> CategoryItem:
        """Add a category.

        Raises:
            ValidationError: If the values don't fit the type.
            CategoryGroupNotFoundError: If its group does not exist.
            CategoryNameTakenError: If another category has the name.
        """
        return self._save(Category(), data, today)

    def change(
        self, category_id: UUID, data: CategoryData, today: date
    ) -> CategoryItem:
        """Replace all the values of a category.

        Only the budget belongs to a month. See `_plan`.

        Raises:
            CategoryNotFoundError: If the category does not exist.
            ValidationError: If the values don't fit the type.
            CategoryGroupNotFoundError: If its group does not exist.
            CategoryNameTakenError: If another category has the name.
        """
        category = self._get(category_id)
        return self._save(category, data, today)

    def delete(self, category_id: UUID) -> None:
        """Delete a category with its rules and budgets.

        Its transactions stay, and become uncategorised.

        Raises:
            CategoryNotFoundError: If the category does not exist.
            VatCategoryInUseError: If the VAT of an invoice counts in it.
        """
        category = self._get(category_id)
        if self.vats.is_category_used(category_id):
            raise VatCategoryInUseError
        self.transactions.remove_category(category_id)
        self.rules.delete_of_category(category_id)
        self.repository.delete(category)
        self.session.commit()

    def import_categories(
        self, categories: Sequence[CategoryData], today: date
    ) -> ImportResult:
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
            # The file says nothing about the groups.
            self._fill(category, replace(data, group_id=category.group_id), today)
            self.repository.add(category)
        self.session.commit()

        updated = len(existing.keys() & set(names))
        return ImportResult(added=len(names) - updated, updated=updated)

    def _get(self, category_id: UUID) -> Category:
        category = self.repository.get_by_id(category_id)
        if category is None:
            raise CategoryNotFoundError
        return category

    def _save(
        self, category: Category, data: CategoryData, today: date
    ) -> CategoryItem:
        _check(data)
        if data.group_id and self.groups.get_by_id(data.group_id) is None:
            raise CategoryGroupNotFoundError
        for other in self.repository.list_all():
            is_same_name = other.name.casefold() == data.name.casefold()
            if is_same_name and other is not category:
                raise CategoryNameTakenError(data.name)
        self._fill(category, data, today)
        self.repository.save(category)
        self.session.commit()
        # So the budgets are in order.
        self.session.refresh(category)
        return CategoryItem.model_validate(category)

    def _fill(self, category: Category, data: CategoryData, today: date) -> None:
        if category.is_vat and data.type is CategoryType.INCOME:
            raise ValidationError(f"{data.name}: VAT is an expense.")
        values = asdict(data)
        amount, month = values.pop("monthly_budget"), values.pop("budget_month")
        for field, value in values.items():
            setattr(category, field, value)
        start_day = self.settings.get().month_start_day
        running = Month.containing(today, start_day).calendar_month
        if amount is None:
            category.budgets = []
        elif data.type is CategoryType.FIXED:
            _plan_fixed(category, amount, running)
        else:
            _plan_variable(category, amount, month or running, running)


def _plan_fixed(category: Category, amount: int, running: date) -> None:
    """Plan an amount from the running month on. Earlier months don't change."""
    # It can have later ones from when it was variable.
    category.budgets = [item for item in category.budgets if item.month <= running]
    if category.budget_in(running) != amount:
        _keep_earlier_months(category, running)
        _set_budget(category, running, amount)


def _plan_variable(category: Category, amount: int, month: date, running: date) -> None:
    """Plan an amount for one month.

    Later months without a budget of their own start from it, but only if they
    are in the future. Every other month keeps what it had.
    """
    if category.budget_in(month) != amount:
        next_month = _shift(month, 1)
        planned = category.budget_in(next_month)
        if planned is not None and next_month <= running:
            _set_budget(category, next_month, planned)
        _keep_earlier_months(category, month)
    _set_budget(category, month, amount)


def _keep_earlier_months(category: Category, month: date) -> None:
    """Keep what is planned before a month that is about to become the first one.

    The months before the first budget have its amount, so they would change too.
    """
    planned = category.budget_in(month)
    if planned is not None and month <= min(item.month for item in category.budgets):
        _set_budget(category, _shift(month, -1), planned)


def _shift(month: date, months: int) -> date:
    return Month(month.year, month.month, 1).shift(months).first_day


def _set_budget(category: Category, month: date, amount: int) -> None:
    for item in category.budgets:
        if item.month == month:
            item.amount = amount
            return
    category.budgets.append(MonthBudget(month=month, amount=amount))


def _check(data: CategoryData) -> None:
    """Check that a category has the fields of its type, and no others."""
    if data.type is CategoryType.INCOME:
        if data.monthly_budget is not None or data.budget_month is not None:
            raise ValidationError(f"{data.name}: income can't have a budget.")
        if data.group_id is not None:
            raise ValidationError(f"{data.name}: income can't have a group.")
        if data.income_source is None:
            raise ValidationError(f"{data.name}: income needs a source.")
        return
    if data.monthly_budget is None:
        raise ValidationError(f"{data.name}: an expense needs a budget.")
    if data.budget_month is not None:
        if data.type is CategoryType.FIXED:
            raise ValidationError(f"{data.name}: a fixed budget is for every month.")
        if data.budget_month.day != 1:
            raise ValidationError("A month is given as its first day.")
    if data.monthly_budget < 0:
        raise ValidationError(f"{data.name}: the budget can't be below zero.")
    if data.income_source is not None or data.is_taxable:
        raise ValidationError(f"{data.name}: only income has a source or tax.")
