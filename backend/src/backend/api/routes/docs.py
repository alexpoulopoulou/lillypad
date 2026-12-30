"""The API docs, which FastAPI would leave open to everyone."""

from typing import Any

from fastapi import APIRouter, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

router = APIRouter(include_in_schema=False)

# FastAPI's page has a script of its own and loads the rest from these sites.
CONTENT_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "base-uri 'none'; "
    "frame-ancestors 'none'; "
    "object-src 'none'"
)


@router.get("/openapi.json", name="openapi_schema")
def get_openapi_schema(request: Request) -> dict[str, Any]:
    """Return the OpenAPI schema of the app."""
    schema: dict[str, Any] = request.app.openapi()
    return schema


@router.get("/docs")
def show_docs(request: Request) -> HTMLResponse:
    """Show the interactive docs."""
    page = get_swagger_ui_html(
        openapi_url=request.app.url_path_for("openapi_schema"),
        title=request.app.title,
    )
    page.headers["Content-Security-Policy"] = CONTENT_POLICY
    return page
