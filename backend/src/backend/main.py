"""Application entry point."""

from fastapi import FastAPI

from backend.api.main import API_PREFIX, api_router


def create_app() -> FastAPI:
    """Create the web app."""
    app = FastAPI(
        title="Lillypad",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )
    app.include_router(api_router)
    return app
