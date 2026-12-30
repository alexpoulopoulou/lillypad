"""Application entry point."""

import httpx2
from fastapi import FastAPI
from fastgate import Provider, ProviderConfig, add_session_middleware

from backend.api.errors import register_error_handlers
from backend.api.main import create_api_router, error_mappings
from backend.core.config import Settings, load_settings

GOOGLE_ISSUER = "https://accounts.google.com"


def create_app(
    settings: Settings | None = None,
    google_transport: httpx2.AsyncBaseTransport | None = None,
) -> FastAPI:
    """Create the web app.

    Args:
        settings: The configuration. Read from the environment by default.
        google_transport: Sends the requests to Google. The tests replace it.
    """
    settings = settings or load_settings()
    app = FastAPI(
        title="Lillypad",
        # The private router has its own routes for these.
        openapi_url=None,
        docs_url=None,
        redoc_url=None,
    )
    app.state.settings = settings
    add_session_middleware(
        app,
        secret_key=settings.session_secret.get_secret_value(),
        https_only=settings.google_redirect_uri.startswith("https://"),
    )
    google = Provider(
        ProviderConfig(
            issuer=GOOGLE_ISSUER,
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            redirect_uri=settings.google_redirect_uri,
        ),
        transport=google_transport,
    )
    register_error_handlers(app, error_mappings)
    app.include_router(create_api_router(google))
    return app
