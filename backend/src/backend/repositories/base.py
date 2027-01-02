"""Base of the repositories."""

from collections.abc import Sequence
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import DeclarativeBase, Session


class BaseRepository[T: DeclarativeBase]:
    """The queries that every table needs.

    A repository flushes, and never commits. The service owns the transaction,
    so it can use several repositories and commit once.

    Attributes:
        model: The table of the repository. Every subclass sets it.
    """

    model: ClassVar[type[Any]]

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, entity_id: UUID) -> T | None:
        """Return the row with this ID, or `None`."""
        entity: T | None = self.session.get(self.model, entity_id)
        return entity

    def has_rows(self) -> bool:
        """Tell if the table has any row."""
        return self.session.scalar(select(self.model.id).limit(1)) is not None

    def add(self, entity: T) -> None:
        """Add a row, which goes to the database with the next flush."""
        self.session.add(entity)

    def save(self, entity: T) -> T:
        """Add or change a row and flush, so its generated values are available."""
        self.add(entity)
        self.flush()
        return entity

    def delete(self, entity: T) -> None:
        """Delete a row and flush."""
        self.session.delete(entity)
        self.flush()

    def delete_all(self) -> None:
        """Delete every row of the table."""
        self.session.execute(delete(self.model))

    def flush(self) -> None:
        """Send the changes to the database, without a commit."""
        self.session.flush()

    def _page(self, statement: Select[T], offset: int, limit: int) -> Sequence[T]:
        """Return one page of the rows. The statement must have an order."""
        return self.session.scalars(statement.offset(offset).limit(limit)).all()
