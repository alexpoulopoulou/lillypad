"""Runs the migrations with the database and the tables of the app."""

from alembic import context
from sqlalchemy import Connection

from backend.core.config import load_job_settings
from backend.core.db import create_db_engine
from backend.models import Base


def run_migrations(connection: Connection) -> None:
    """Run the migrations on an open connection."""
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Migrations need a database connection.")

given_connection = context.config.attributes.get("connection")
if given_connection is not None:
    # The tests pass their own connection.
    run_migrations(given_connection)
else:
    with create_db_engine(load_job_settings()).connect() as new_connection:
        run_migrations(new_connection)
