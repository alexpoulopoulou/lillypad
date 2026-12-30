from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import PostgresDsn

from backend.core.config import Settings
from backend.main import create_app


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url=PostgresDsn("postgresql+psycopg://test:test@localhost:5432/test"),
    )


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings))


@pytest.fixture
def app_schema(settings: Settings) -> dict[str, Any]:
    return create_app(settings).openapi()
