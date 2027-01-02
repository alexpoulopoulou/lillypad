"""Errors about categories."""

from backend.exceptions.base import ConflictError, NotFoundError


class CategoryNotFoundError(NotFoundError):
    """Signal that a category does not exist."""

    def __init__(self) -> None:
        super().__init__("Category")


class CategoryGroupNotFoundError(NotFoundError):
    """Signal that a group of categories does not exist."""

    def __init__(self) -> None:
        super().__init__("Group")


class GroupNameTakenError(ConflictError):
    """Signal that another group has the same name."""

    def __init__(self, name: str) -> None:
        super().__init__(f"There is already a group with the name {name}.")


class CategoryNameTakenError(ConflictError):
    """Signal that another category has the same name."""

    def __init__(self, name: str) -> None:
        super().__init__(f"There is already a category with the name {name}.")


class VatCategoryInUseError(ConflictError):
    """Signal that the VAT of invoices counts in the category."""

    def __init__(self) -> None:
        super().__init__("The VAT of your invoices counts in this category.")
