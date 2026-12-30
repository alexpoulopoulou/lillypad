from pathlib import Path

import pytest

from backend.core.config import ConfigurationError, load_settings

DATABASE_URL = "postgresql+psycopg://user:hidden-password@localhost:5432/app"

ENVIRONMENT = {
    "DATABASE_URL": DATABASE_URL,
    "GOOGLE_CLIENT_ID": "client",
    "GOOGLE_CLIENT_SECRET": "hidden-client-secret",
    "GOOGLE_REDIRECT_URI": "http://localhost:8000/api/v1/auth/callback",
    "SESSION_SECRET": "hidden-session-secret-of-32-characters",
    "ALLOWED_EMAIL": "me@example.com",
}


@pytest.fixture(autouse=True)
def empty_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep the developer's own environment and .env file out of the tests."""
    for name in ENVIRONMENT:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)


def test_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in ENVIRONMENT.items():
        monkeypatch.setenv(name, value)

    assert str(load_settings().database_url) == DATABASE_URL


def test_settings_come_from_an_env_file(tmp_path: Path) -> None:
    lines = [f"{name}={value}" for name, value in ENVIRONMENT.items()]
    (tmp_path / ".env").write_text("\n".join([*lines, "UNKNOWN=ignored"]))

    assert str(load_settings().database_url) == DATABASE_URL


def test_missing_setting_is_named() -> None:
    with pytest.raises(ConfigurationError, match="DATABASE_URL: Field required"):
        load_settings()


def test_invalid_setting_is_named_without_its_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "mysql://user:hidden-password@localhost/app")

    with pytest.raises(ConfigurationError, match="DATABASE_URL") as error:
        load_settings()

    assert "hidden-password" not in str(error.value)


def test_secrets_are_not_in_the_representation(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in ENVIRONMENT.items():
        monkeypatch.setenv(name, value)

    assert "hidden" not in repr(load_settings())


def test_short_session_secret_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in ENVIRONMENT.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("SESSION_SECRET", "too-short")

    with pytest.raises(ConfigurationError, match="SESSION_SECRET"):
        load_settings()
