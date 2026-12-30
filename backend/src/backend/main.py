"""Application entry point."""

from fastapi import FastAPI

from backend.api.errors import register_error_handlers
from backend.api.main import API_PREFIX, api_router, error_mappings
from backend.core.config import Settings, load_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the web app.

    Args:
        settings: The configuration. Read from the environment by default.
    """
    settings = settings or load_settings()
    app = FastAPI(
        title="Lillypad",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )
    app.state.settings = settings
    register_error_handlers(app, error_mappings)
    app.include_router(api_router)
    return app
