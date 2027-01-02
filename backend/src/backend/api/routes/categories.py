"""Routes of the categories."""

from uuid import UUID

from fastapi import APIRouter

from backend.api.deps import CategoryServiceDep, TodayDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import (
    CategoryNameTakenError,
    CategoryNotFoundError,
    VatCategoryInUseError,
)
from backend.models.category_schemas import CategoryInput, CategoryItem, PlannedVat

router = APIRouter(prefix="/categories", tags=["categories"])

error_statuses: ErrorStatuses = {
    CategoryNotFoundError: 404,
    CategoryNameTakenError: 409,
    VatCategoryInUseError: 409,
}


@router.get("")
def list_categories(service: CategoryServiceDep) -> list[CategoryItem]:
    """Return every category by name."""
    return service.list_all()


@router.get("/planned-vat")
def list_planned_vat(service: CategoryServiceDep) -> list[PlannedVat]:
    """Return the VAT of the invoices of each month.

    It is planned on top of the budget of its category.
    """
    return service.list_planned_vat()


@router.post("", status_code=201)
def add_category(
    service: CategoryServiceDep, category: CategoryInput, today: TodayDep
) -> CategoryItem:
    """Add a category."""
    return service.add(category.to_data(), today)


@router.put("/{category_id}")
def change_category(
    service: CategoryServiceDep,
    category_id: UUID,
    category: CategoryInput,
    today: TodayDep,
) -> CategoryItem:
    """Replace all the values of a category.

    The budget of a fixed expense counts from the running month on. The one of a
    variable expense is for one month, and later ones start from it.
    """
    return service.change(category_id, category.to_data(), today)


@router.delete("/{category_id}", status_code=204)
def delete_category(service: CategoryServiceDep, category_id: UUID) -> None:
    """Delete a category. Its transactions become uncategorised."""
    service.delete(category_id)
