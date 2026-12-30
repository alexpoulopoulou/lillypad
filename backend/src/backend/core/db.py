"""The connection to the database."""

from sqlalchemy import Engine, create_engine

from backend.core.config import JobSettings


def create_db_engine(settings: JobSettings) -> Engine:
    """Create the engine. It connects when the first query runs."""
    # The check before each use replaces a connection that a restart closed.
    # The values of a query can be private, so they stay out of error messages.
    return create_engine(
        str(settings.database_url), pool_pre_ping=True, hide_parameters=True
    )
