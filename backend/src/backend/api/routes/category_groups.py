"""Routes of the groups of categories."""

from uuid import UUID

from fastapi import APIRouter

from backend.api.deps import CategoryGroupServiceDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import CategoryGroupNotFoundError, GroupNameTakenError
from backend.models.category_group_schemas import CategoryGroupInput, CategoryGroupItem

router = APIRouter(prefix="/category-groups", tags=["categories"])

error_statuses: ErrorStatuses = {
    CategoryGroupNotFoundError: 404,
    GroupNameTakenError: 409,
}


@router.get("")
def list_groups(service: CategoryGroupServiceDep) -> list[CategoryGroupItem]:
    """Return every group by name."""
    return service.list_all()


@router.post("", status_code=201)
def add_group(
    service: CategoryGroupServiceDep, group: CategoryGroupInput
) -> CategoryGroupItem:
    """Add a group."""
    return service.add(group.name)


@router.put("/{group_id}")
def rename_group(
    service: CategoryGroupServiceDep, group_id: UUID, group: CategoryGroupInput
) -> CategoryGroupItem:
    """Give a group another name."""
    return service.rename(group_id, group.name)


@router.delete("/{group_id}", status_code=204)
def delete_group(service: CategoryGroupServiceDep, group_id: UUID) -> None:
    """Delete a group. Its categories stay, without a group."""
    service.delete(group_id)
