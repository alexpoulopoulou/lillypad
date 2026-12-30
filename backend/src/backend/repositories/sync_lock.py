"""A lock that lets only one sync run at a time."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, text

# Any number works, if nothing else in the database uses the same one.
KEY = 7_301_402


class SyncLock:
    """A lock in the database, so it also counts for another process.

    Postgres frees it when the connection closes, so a crash can't leave it
    locked. It has a connection of its own, because a sync commits many times.
    """

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    @contextmanager
    def hold(self) -> Iterator[bool]:
        """Try to take the lock, and give if it worked. It never waits."""
        with self.engine.connect() as connection:
            connection = connection.execution_options(isolation_level="AUTOCOMMIT")
            key = {"key": KEY}
            is_mine = connection.scalar(text("select pg_try_advisory_lock(:key)"), key)
            try:
                yield bool(is_mine)
            finally:
                if is_mine:
                    connection.execute(text("select pg_advisory_unlock(:key)"), key)
