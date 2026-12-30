"""Configuration, read from the environment."""

from typing import Self

from joserfc.errors import JoseError
from joserfc.jwk import RSAKey
from pydantic import (
    DirectoryPath,
    Field,
    PostgresDsn,
    SecretStr,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(Exception):
    """Signal that the environment does not hold a valid configuration."""


class JobSettings(BaseSettings):
    r"""The configuration of a job, such as the daily sync.

    Secrets are hidden in the representation, so they never end up in a log.

    Attributes:
        database_url: The URL of the Postgres database, with its password.
        enable_banking_app_id: The ID of the application at Enable Banking. The
            app works without the next three too, but then no bank can be linked.
        enable_banking_private_key: The RSA key of that application, in the PEM
            format. Line breaks can be written as `\n`.
        enable_banking_redirect_uri: The URL that a bank sends the user back to,
            exactly as in that application.
    """

    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_ignore_empty=True
    )

    database_url: PostgresDsn = Field(repr=False)
    enable_banking_app_id: str | None = None
    enable_banking_private_key: SecretStr | None = None
    enable_banking_redirect_uri: str | None = Field(
        None, pattern=r"^https?://.+/api/v1/bank/callback$"
    )

    @field_validator("enable_banking_private_key")
    @classmethod
    def _check_private_key(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None
        pem = value.get_secret_value().replace("\\n", "\n")
        try:
            is_private = RSAKey.import_key(pem).is_private
        except ValueError, TypeError, JoseError:
            is_private = False
        if not is_private:
            raise ValueError("This is not a private RSA key in the PEM format.")
        return SecretStr(pem)

    @model_validator(mode="after")
    def _check_enable_banking(self) -> Self:
        # The hosting always sets the URL, so alone it doesn't count.
        secrets = (self.enable_banking_app_id, self.enable_banking_private_key)
        if any(secrets) and not all((*secrets, self.enable_banking_redirect_uri)):
            raise ValueError("Set every ENABLE_BANKING setting, or none of them.")
        return self


class Settings(JobSettings):
    """The configuration of the web app.

    Attributes:
        google_client_id: The ID of the Google OAuth client.
        google_client_secret: The secret of the Google OAuth client.
        google_redirect_uri: The URL of the sign-in callback, exactly as in the
            Google client. With HTTPS, the session cookie is only sent over HTTPS.
        session_secret: The key that signs the session cookie.
        allowed_email: The email address of the only account that can use the app.
        frontend_dir: The folder of the built frontend. Without one, the app only
            has the API, such as in development.
    """

    google_client_id: str = Field(min_length=1)
    google_client_secret: SecretStr = Field(min_length=1)
    google_redirect_uri: str = Field(pattern=r"^https?://.+/api/v1/auth/callback$")
    session_secret: SecretStr = Field(min_length=32)
    allowed_email: str = Field(pattern=r"^[^@\s]+@[^@\s]+$")
    frontend_dir: DirectoryPath | None = None


def load_settings() -> Settings:
    """Load the settings of the web app.

    Raises:
        ConfigurationError: If a value is missing or not valid.
    """
    return _load(Settings)


def load_job_settings() -> JobSettings:
    """Load the settings of a job, which needs no sign-in.

    Raises:
        ConfigurationError: If a value is missing or not valid.
    """
    return _load(JobSettings)


def _load[SettingsType: JobSettings](kind: type[SettingsType]) -> SettingsType:
    """Load settings from the environment and the `.env` file.

    The message of an error names the settings, and never holds their values.
    """
    try:
        return kind()
    except ValidationError as error:
        problems = [
            f"{'.'.join(str(part) for part in problem['loc']).upper()}: {problem['msg']}"
            for problem in error.errors(include_input=False)
        ]
    raise ConfigurationError("Check these settings: " + "; ".join(problems))
