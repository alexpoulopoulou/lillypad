import pytest
from fastapi import FastAPI, HTTPException, Query
from fastapi.testclient import TestClient

from backend.api.errors import register_error_handlers
from backend.exceptions import (
    ConflictError,
    NotFoundError,
    ServiceError,
    ValidationError,
)


class UnmappedError(ServiceError):
    """Signal an error that no route module maps."""


ERRORS = {
    "not-found": NotFoundError("Account"),
    "validation": ValidationError("The month start day must be from 1 to 28."),
    "conflict": ConflictError("A category with this name already exists."),
    "unmapped": UnmappedError("internal detail"),
    "unexpected": RuntimeError("internal detail"),
    "http": HTTPException(403, "Not allowed.", headers={"X-Reason": "test"}),
    "http-object": HTTPException(400, {"code": "internal detail"}),
}


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    register_error_handlers(
        app, [{NotFoundError: 404, ValidationError: 400}, {ConflictError: 409}]
    )

    @app.get("/raise/{name}")
    def raise_error(name: str) -> None:
        raise ERRORS[name]

    @app.get("/items")
    def list_items(limit: int = Query(le=10)) -> int:
        return limit

    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("name", "status_code", "detail"),
    [
        ("not-found", 404, "Account not found."),
        ("validation", 400, "The month start day must be from 1 to 28."),
        ("conflict", 409, "A category with this name already exists."),
    ],
)
def test_service_errors_get_their_mapped_status(
    client: TestClient, name: str, status_code: int, detail: str
) -> None:
    response = client.get(f"/raise/{name}")

    assert response.status_code == status_code
    assert response.json() == {"detail": detail, "errors": []}


@pytest.mark.parametrize("name", ["unmapped", "unexpected"])
def test_other_errors_hide_internal_details(client: TestClient, name: str) -> None:
    response = client.get(f"/raise/{name}")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal Server Error", "errors": []}


def test_http_errors_keep_their_message_and_headers(client: TestClient) -> None:
    response = client.get("/raise/http")

    assert response.status_code == 403
    assert response.json() == {"detail": "Not allowed.", "errors": []}
    assert response.headers["X-Reason"] == "test"


def test_http_errors_without_text_use_the_status_name(client: TestClient) -> None:
    response = client.get("/raise/http-object")

    assert response.json() == {"detail": "Bad Request", "errors": []}


def test_unknown_route_uses_the_format(client: TestClient) -> None:
    response = client.get("/nothing")

    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found", "errors": []}


def test_validation_errors_name_the_field(client: TestClient) -> None:
    response = client.get("/items", params={"limit": "12345"})

    assert response.status_code == 422
    assert response.json() == {
        "detail": "The request is not valid.",
        "errors": [
            {
                "field": "query.limit",
                "message": "Input should be less than or equal to 10",
            }
        ],
    }


def test_the_schema_documents_the_format(app_schema: dict[str, object]) -> None:
    paths = app_schema["paths"]
    assert isinstance(paths, dict)

    for operations in paths.values():
        for operation in operations.values():
            content = operation["responses"]["default"]["content"]
            assert content["application/json"]["schema"] == {
                "$ref": "#/components/schemas/ErrorResponse"
            }
            assert "422" not in operation["responses"]
