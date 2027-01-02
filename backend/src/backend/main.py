"""Application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
from fastapi import FastAPI
from fastgate import Provider, ProviderConfig, add_session_middleware

from backend.api.errors import register_error_handlers
from backend.api.frontend import FrontendFiles
from backend.api.main import create_api_router, error_mappings
from backend.api.security_headers import SecurityHeadersMiddleware
from backend.core.config import Settings, load_settings
from backend.core.db import create_db_engine
from backend.services.enable_banking import create_bank_client
from backend.services.google_drive import create_drive_client

GOOGLE_ISSUER = "https://accounts.google.com"


@asynccontextmanager
async def close_connections(app: FastAPI) -> AsyncIterator[None]:
    """Close the connections when the app stops."""
    yield
    if app.state.bank_client is not None:
        app.state.bank_client.close()
    app.state.drive_client.close()
    app.state.engine.dispose()


def create_app(
    settings: Settings | None = None,
    google_transport: httpx2.AsyncBaseTransport | None = None,
    bank_transport: httpx2.BaseTransport | None = None,
    drive_transport: httpx2.BaseTransport | None = None,
) -> FastAPI:
    """Create the web app.

    Args:
        settings: The configuration. Read from the environment by default.
        google_transport: Sends the requests to Google. The tests replace it.
        bank_transport: The same for the requests to Enable Banking.
        drive_transport: The same for the requests to Google Drive.
    """
    settings = settings or load_settings()
    app = FastAPI(
        title="Lillypad",
        # The private router has its own routes for these.
        openapi_url=None,
        docs_url=None,
        redoc_url=None,
        lifespan=close_connections,
    )
    app.state.settings = settings
    app.state.engine = create_db_engine(settings)
    app.state.bank_client = create_bank_client(settings, bank_transport)
    app.state.drive_client = create_drive_client(settings, drive_transport)
    add_session_middleware(
        app,
        secret_key=settings.session_secret.get_secret_value(),
        https_only=settings.google_redirect_uri.startswith("https://"),
    )
    app.add_middleware(SecurityHeadersMiddleware)
    google = Provider(
        ProviderConfig(
            issuer=GOOGLE_ISSUER,
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            redirect_uri=settings.google_redirect_uri,
        ),
        transport=google_transport,
    )
    # Google always asks which account to use. Otherwise it signs a visitor whose
    # account was refused in with the same one again.
    google.client.authorize_params = {"prompt": "select_account"}
    register_error_handlers(app, error_mappings)
    app.include_router(create_api_router(google))
    if settings.frontend_dir is not None:
        # It answers every address that the API doesn't have, so it comes last.
        app.mount("/", FrontendFiles(directory=settings.frontend_dir))
    return app
