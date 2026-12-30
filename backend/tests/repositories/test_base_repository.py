from uuid import UUID, uuid7

import pytest
from sqlalchemy import Connection, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from backend.models.mixins import PrimaryKeyMixin
from backend.repositories.base import BaseRepository


class TableBase(DeclarativeBase):
    """Keeps the test table away from the tables of the app."""


class Note(PrimaryKeyMixin, TableBase):
    __tablename__ = "note"

    text: Mapped[str]
    number: Mapped[int] = mapped_column(server_default="7")


class NoteRepository(BaseRepository[Note]):
    model = Note

    def list_page(self, offset: int, limit: int) -> list[str]:
        statement = select(Note).order_by(Note.text)
        return [note.text for note in self._page(statement, offset, limit)]


@pytest.fixture
def repository(session: Session, connection: Connection) -> NoteRepository:
    TableBase.metadata.create_all(connection)
    return NoteRepository(session)


def test_save_fills_in_generated_values(repository: NoteRepository) -> None:
    note = repository.save(Note(text="a"))

    assert isinstance(note.id, UUID)
    assert note.number == 7


def test_saved_row_disappears_after_a_rollback(
    repository: NoteRepository, session: Session
) -> None:
    note_id = repository.save(Note(text="a")).id
    assert repository.get_by_id(note_id) is not None

    session.rollback()

    assert repository.get_by_id(note_id) is None


def test_saved_row_stays_after_a_commit(
    repository: NoteRepository, session: Session
) -> None:
    note_id = repository.save(Note(text="a")).id

    session.commit()
    session.rollback()

    assert repository.get_by_id(note_id) is not None


def test_add_waits_for_the_next_flush(
    repository: NoteRepository, session: Session
) -> None:
    note = Note(text="a")
    repository.add(note)
    assert note in session.new

    repository.flush()

    assert repository.get_by_id(note.id) is note


def test_delete(repository: NoteRepository) -> None:
    note = repository.save(Note(text="a"))

    repository.delete(note)

    assert repository.get_by_id(note.id) is None


def test_unknown_id(repository: NoteRepository) -> None:
    assert repository.get_by_id(uuid7()) is None


def test_has_rows(repository: NoteRepository) -> None:
    assert not repository.has_rows()

    repository.save(Note(text="a"))

    assert repository.has_rows()


def test_page(repository: NoteRepository) -> None:
    for text in "cabd":
        repository.add(Note(text=text))
    repository.flush()

    assert repository.list_page(offset=1, limit=2) == ["b", "c"]
