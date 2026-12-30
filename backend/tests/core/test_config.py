from pathlib import Path

import pytest
from joserfc.jwk import RSAKey

from backend.core.config import (
    ConfigurationError,
    load_job_settings,
    load_settings,
)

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
    for name in (*ENVIRONMENT, *BANK_ENVIRONMENT, "ENABLE_BANKING_PRIVATE_KEY"):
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


BANK_ENVIRONMENT = {
    "ENABLE_BANKING_APP_ID": "app",
    "ENABLE_BANKING_REDIRECT_URI": "https://localhost/api/v1/bank/callback",
}


def set_environment(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for name, value in (ENVIRONMENT | BANK_ENVIRONMENT | values).items():
        monkeypatch.setenv(name, value)


def test_private_key_can_be_on_one_line(monkeypatch: pytest.MonkeyPatch) -> None:
    pem = RSAKey.generate_key(2048).as_pem(private=True).decode()
    one_line = pem.replace("\n", "\\n")
    set_environment(monkeypatch, ENABLE_BANKING_PRIVATE_KEY=one_line)

    settings = load_settings()

    assert settings.enable_banking_private_key is not None
    assert settings.enable_banking_private_key.get_secret_value() == pem
    assert pem.splitlines()[1] not in repr(settings)


def test_banks_are_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    set_environment(monkeypatch, **dict.fromkeys(BANK_ENVIRONMENT, ""))

    assert load_settings().enable_banking_app_id is None


def test_wrong_private_key_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    public_key = RSAKey.generate_key(2048).as_pem(private=False).decode()

    for wrong in ("hidden-key", public_key):
        set_environment(monkeypatch, ENABLE_BANKING_PRIVATE_KEY=wrong)
        with pytest.raises(ConfigurationError, match="not a private RSA key") as error:
            load_settings()
        assert wrong not in str(error.value)


def test_half_of_the_bank_settings_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    set_environment(monkeypatch)

    with pytest.raises(ConfigurationError, match="or none of them"):
        load_settings()


def test_bank_url_alone_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    set_environment(monkeypatch, ENABLE_BANKING_APP_ID="")

    assert load_settings().enable_banking_app_id is None


def test_job_needs_no_sign_in_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)

    assert str(load_job_settings().database_url) == DATABASE_URL
