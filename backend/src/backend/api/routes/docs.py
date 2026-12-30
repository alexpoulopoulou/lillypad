"""The API docs, which FastAPI would leave open to everyone."""

from typing import Any

from fastapi import APIRouter, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

router = APIRouter(include_in_schema=False)


@router.get("/openapi.json", name="openapi_schema")
def get_openapi_schema(request: Request) -> dict[str, Any]:
    """Return the OpenAPI schema of the app."""
    schema: dict[str, Any] = request.app.openapi()
    return schema


@router.get("/docs")
def show_docs(request: Request) -> HTMLResponse:
    """Show the interactive docs."""
    return get_swagger_ui_html(
        openapi_url=request.app.url_path_for("openapi_schema"),
        title=request.app.title,
    )
