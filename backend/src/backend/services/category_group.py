"""Manages the groups of categories."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import CategoryGroupNotFoundError, GroupNameTakenError
from backend.models import CategoryGroup
from backend.models.category_group_schemas import CategoryGroupItem
from backend.repositories.category import CategoryRepository
from backend.repositories.category_group import CategoryGroupRepository


class CategoryGroupService:
    """Manages the groups of categories."""

    def __init__(
        self,
        session: Session,
        repository: CategoryGroupRepository,
        categories: CategoryRepository,
    ) -> None:
        self.session = session
        self.repository = repository
        self.categories = categories

    def list_all(self) -> list[CategoryGroupItem]:
        """Return every group by name."""
        return [
            CategoryGroupItem.model_validate(item)
            for item in self.repository.list_all()
        ]

    def add(self, name: str) -> CategoryGroupItem:
        """Add a group.

        Raises:
            GroupNameTakenError: If another group has the name.
        """
        return self._save(CategoryGroup(), name)

    def rename(self, group_id: UUID, name: str) -> CategoryGroupItem:
        """Give a group another name.

        Raises:
            CategoryGroupNotFoundError: If the group does not exist.
            GroupNameTakenError: If another group has the name.
        """
        return self._save(self._get(group_id), name)

    def delete(self, group_id: UUID) -> None:
        """Delete a group. Its categories stay, without a group.

        Raises:
            CategoryGroupNotFoundError: If the group does not exist.
        """
        group = self._get(group_id)
        self.categories.remove_group(group_id)
        self.repository.delete(group)
        self.session.commit()

    def _get(self, group_id: UUID) -> CategoryGroup:
        group = self.repository.get_by_id(group_id)
        if group is None:
            raise CategoryGroupNotFoundError
        return group

    def _save(self, group: CategoryGroup, name: str) -> CategoryGroupItem:
        for other in self.repository.list_all():
            if other.name.casefold() == name.casefold() and other is not group:
                raise GroupNameTakenError(name)
        group.name = name
        self.repository.save(group)
        self.session.commit()
        return CategoryGroupItem.model_validate(group)
