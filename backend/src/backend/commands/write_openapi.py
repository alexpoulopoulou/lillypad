"""Writes the API schema to a file: `python -m backend.commands.write_openapi`.

The frontend makes its types from this file.
"""

import json
from pathlib import Path

from pydantic import PostgresDsn, SecretStr

from backend.core.config import Settings
from backend.main import create_app

FILE = Path("openapi.json")


def make_openapi_text() -> str:
    """Return the OpenAPI schema as JSON.

    The schema doesn't depend on the settings, so these are placeholders. The app
    only connects to the database and to Google when a request needs them.
    """
    settings = Settings(
        _env_file=None,
        database_url=PostgresDsn("postgresql+psycopg://localhost/unused"),
        google_client_id="unused",
        google_client_secret=SecretStr("unused"),
        google_redirect_uri="http://localhost/api/v1/auth/callback",
        session_secret=SecretStr("unused" * 6),
        allowed_email="unused@example.com",
        enable_banking_app_id=None,
        enable_banking_private_key=None,
        enable_banking_redirect_uri=None,
        frontend_dir=None,
    )
    schema = create_app(settings).openapi()
    return json.dumps(schema, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    """Write the schema to the current folder."""
    FILE.write_text(make_openapi_text(), encoding="utf-8")
    print(f"Wrote {FILE}.")


if __name__ == "__main__":
    main()
