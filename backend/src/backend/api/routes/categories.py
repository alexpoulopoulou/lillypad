"""Routes of the categories."""

from uuid import UUID

from fastapi import APIRouter

from backend.api.deps import CategoryServiceDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import CategoryNameTakenError, CategoryNotFoundError
from backend.models.category_schemas import CategoryInput, CategoryItem

router = APIRouter(prefix="/categories", tags=["categories"])

error_statuses: ErrorStatuses = {
    CategoryNotFoundError: 404,
    CategoryNameTakenError: 409,
}


@router.get("")
def list_categories(service: CategoryServiceDep) -> list[CategoryItem]:
    """Return every category by name."""
    return service.list_all()


@router.post("", status_code=201)
def add_category(service: CategoryServiceDep, category: CategoryInput) -> CategoryItem:
    """Add a category."""
    return service.add(category.to_data())


@router.put("/{category_id}")
def change_category(
    service: CategoryServiceDep, category_id: UUID, category: CategoryInput
) -> CategoryItem:
    """Replace all the values of a category."""
    return service.change(category_id, category.to_data())


@router.delete("/{category_id}", status_code=204)
def delete_category(service: CategoryServiceDep, category_id: UUID) -> None:
    """Delete a category. Its transactions become uncategorised."""
    service.delete(category_id)
