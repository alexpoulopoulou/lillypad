import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.api.deps import SessionDep, get_session


@pytest.fixture
def app(app: FastAPI) -> FastAPI:
    """Give the app with its own sessions, and not the ones of the tests."""
    del app.dependency_overrides[get_session]
    return app


def test_route_can_query_the_database(app: FastAPI, client: TestClient) -> None:
    @app.get("/sum")
    def add(session: SessionDep) -> int:
        return int(session.scalar(text("select 1 + 1")) or 0)

    assert client.get("/sum").json() == 2


def test_session_does_not_commit_by_itself(app: FastAPI, client: TestClient) -> None:
    # A temporary table lives as long as its connection, which the pool keeps.
    @app.post("/write")
    def write(session: SessionDep) -> None:
        session.execute(text("create temporary table not_committed (id int)"))

    @app.get("/exists")
    def exists(session: SessionDep) -> bool:
        query = text("select to_regclass('not_committed') is not null")
        return bool(session.scalar(query))

    assert client.post("/write").status_code == 200
    assert client.get("/exists").json() is False
