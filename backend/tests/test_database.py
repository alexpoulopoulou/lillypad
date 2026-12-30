"""Tests of the migrations, and of the isolation between tests."""

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Connection, inspect, text
from sqlalchemy.orm import Session

from backend.api.deps import SessionDep


def test_migrations_can_be_undone_and_applied(
    connection: Connection, alembic_config: Config
) -> None:
    alembic_config.attributes["connection"] = connection

    command.downgrade(alembic_config, "base")
    assert inspect(connection).get_table_names() == ["alembic_version"]

    command.upgrade(alembic_config, "head")


def test_migrations_match_the_tables(
    connection: Connection, alembic_config: Config
) -> None:
    alembic_config.attributes["connection"] = connection

    command.check(alembic_config)


@pytest.mark.parametrize("run", [1, 2])
def test_commit_stays_inside_the_test(
    run: int, app: FastAPI, client: TestClient, session: Session
) -> None:
    @app.post("/commit")
    def commit(session: SessionDep) -> None:
        session.execute(text("create table committed (id int)"))
        session.commit()

    @app.post("/forget")
    def forget(session: SessionDep) -> None:
        session.execute(text("create table forgotten (id int)"))

    client.post("/commit").raise_for_status()
    client.post("/forget").raise_for_status()

    # The second run fails at "create table" if the first one leaves its table.
    assert inspect(session.connection()).has_table("committed")
    assert not inspect(session.connection()).has_table("forgotten")
