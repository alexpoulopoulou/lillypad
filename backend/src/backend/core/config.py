"""Configuration, read from the environment."""

from pydantic import Field, PostgresDsn, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(Exception):
    """Signal that the environment does not hold a valid configuration."""


class Settings(BaseSettings):
    """The configuration of the app.

    Secrets have `repr=False`, so they never end up in a log.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: PostgresDsn = Field(repr=False)


def load_settings() -> Settings:
    """Load the settings from the environment and the `.env` file.

    Raises:
        ConfigurationError: If a value is missing or not valid. The message
            names the settings, and never holds their values.
    """
    try:
        return Settings()
    except ValidationError as error:
        problems = [
            f"{'.'.join(str(part) for part in problem['loc']).upper()}: {problem['msg']}"
            for problem in error.errors(include_input=False)
        ]
    raise ConfigurationError("Check these settings: " + "; ".join(problems))
