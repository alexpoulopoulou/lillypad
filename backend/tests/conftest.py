import os
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fake_bank import PRIVATE_KEY, FakeEnableBanking
from fake_google import FakeGoogle, sign_in
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import PostgresDsn, SecretStr
from sqlalchemy import Connection, Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from backend.api.deps import get_now, get_session
from backend.core.config import Settings
from backend.main import create_app
from backend.services.metrics.months import get_today

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://lillypad:lillypad@localhost:5432/lillypad_test",
)

# The date of today in the tests of the API.
TODAY = date(2026, 3, 20)
NOW = datetime(2026, 3, 20, 12, tzinfo=UTC)


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(Path(__file__).parent.parent / "alembic.ini")


@pytest.fixture(scope="session")
def empty_database() -> Iterator[Engine]:
    """Create the test database again, so nothing is left from the last run."""
    url = make_url(TEST_DATABASE_URL)
    name = url.database or ""
    # The tests delete this database, so it must never be another one.
    assert name.endswith("_test"), "The name of the test database must end in _test."
    server = create_engine(
        url.set(database="postgres"), isolation_level="AUTOCOMMIT", pool_pre_ping=True
    )
    with server.connect() as connection:
        connection.execute(text(f'drop database if exists "{name}" with (force)'))
        connection.execute(text(f'create database "{name}"'))
    server.dispose()
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def database(empty_database: Engine, alembic_config: Config) -> Engine:
    """Give the test database with every migration applied."""
    with empty_database.begin() as connection:
        alembic_config.attributes["connection"] = connection
        command.upgrade(alembic_config, "head")
    return empty_database


@pytest.fixture
def connection(database: Engine) -> Iterator[Connection]:
    """Give a connection that undoes everything after the test."""
    with database.connect() as connection:
        transaction = connection.begin()
        yield connection
        transaction.rollback()


def open_session(connection: Connection) -> Session:
    """Open a session that can commit, but only inside the test's transaction."""
    return Session(connection, join_transaction_mode="create_savepoint")


@pytest.fixture
def session(connection: Connection) -> Iterator[Session]:
    with open_session(connection) as session:
        yield session


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url=PostgresDsn(TEST_DATABASE_URL),
        google_client_id="test-client",
        google_client_secret=SecretStr("test-client-secret"),
        google_redirect_uri="https://testserver/api/v1/auth/callback",
        session_secret=SecretStr("a-session-secret-for-the-tests-only"),
        allowed_email="me@example.com",
        enable_banking_app_id="test-app",
        enable_banking_private_key=SecretStr(PRIVATE_KEY),
        enable_banking_redirect_uri="https://testserver/api/v1/bank/callback",
    )


@pytest.fixture
def google() -> FakeGoogle:
    return FakeGoogle()


@pytest.fixture
def bank() -> FakeEnableBanking:
    return FakeEnableBanking()


@pytest.fixture
def app(
    settings: Settings,
    google: FakeGoogle,
    bank: FakeEnableBanking,
    connection: Connection,
) -> FastAPI:
    app = create_app(
        settings,
        google_transport=google,
        bank_transport=bank,
        drive_transport=google,
    )

    def get_test_session() -> Iterator[Session]:
        with open_session(connection) as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session
    app.dependency_overrides[get_today] = lambda: TODAY
    app.dependency_overrides[get_now] = lambda: NOW
    return app


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    # HTTPS, because the session cookie is only sent over HTTPS.
    return TestClient(app, base_url="https://testserver", follow_redirects=False)


@pytest.fixture
def app_schema(app: FastAPI) -> dict[str, Any]:
    return app.openapi()


@pytest.fixture
def user(client: TestClient, google: FakeGoogle) -> TestClient:
    """Give a client that the allowed account signed in with."""
    sign_in(client, google)
    return client
