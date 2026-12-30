from pathlib import Path

import pytest

from backend.core.config import ConfigurationError, load_settings

DATABASE_URL = "postgresql+psycopg://user:hidden-password@localhost:5432/app"


@pytest.fixture(autouse=True)
def empty_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep the developer's own environment and .env file out of the tests."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.chdir(tmp_path)


def test_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)

    assert str(load_settings().database_url) == DATABASE_URL


def test_settings_come_from_an_env_file(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(f"DATABASE_URL={DATABASE_URL}\nUNKNOWN=ignored\n")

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
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)

    assert "hidden-password" not in repr(load_settings())
