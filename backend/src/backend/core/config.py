"""Configuration, read from the environment."""

from pydantic import Field, PostgresDsn, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(Exception):
    """Signal that the environment does not hold a valid configuration."""


class Settings(BaseSettings):
    """The configuration of the app.

    Secrets are hidden in the representation, so they never end up in a log.

    Attributes:
        database_url: The URL of the Postgres database, with its password.
        google_client_id: The ID of the Google OAuth client.
        google_client_secret: The secret of the Google OAuth client.
        google_redirect_uri: The URL of the sign-in callback, exactly as in the
            Google client. With HTTPS, the session cookie is only sent over HTTPS.
        session_secret: The key that signs the session cookie.
        allowed_email: The email address of the only account that can use the app.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: PostgresDsn = Field(repr=False)
    google_client_id: str = Field(min_length=1)
    google_client_secret: SecretStr = Field(min_length=1)
    google_redirect_uri: str = Field(pattern=r"^https?://.+/api/v1/auth/callback$")
    session_secret: SecretStr = Field(min_length=32)
    allowed_email: str = Field(pattern=r"^[^@\s]+@[^@\s]+$")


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
