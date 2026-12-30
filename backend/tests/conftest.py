from typing import Any

import pytest
from fake_google import FakeGoogle
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import PostgresDsn, SecretStr

from backend.core.config import Settings
from backend.main import create_app


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url=PostgresDsn(
            "postgresql+psycopg://lillypad:lillypad@localhost:5432/lillypad"
        ),
        google_client_id="test-client",
        google_client_secret=SecretStr("test-client-secret"),
        google_redirect_uri="https://testserver/api/v1/auth/callback",
        session_secret=SecretStr("a-session-secret-for-the-tests-only"),
        allowed_email="me@example.com",
    )


@pytest.fixture
def google() -> FakeGoogle:
    return FakeGoogle()


@pytest.fixture
def app(settings: Settings, google: FakeGoogle) -> FastAPI:
    return create_app(settings, google_transport=google)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    # HTTPS, because the session cookie is only sent over HTTPS.
    return TestClient(app, base_url="https://testserver", follow_redirects=False)


@pytest.fixture
def app_schema(app: FastAPI) -> dict[str, Any]:
    return app.openapi()
