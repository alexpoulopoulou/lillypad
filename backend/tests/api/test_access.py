"""Every route is private, unless it is in the list below."""

from collections.abc import Iterator

import pytest
from fake_google import FakeGoogle, sign_in
from fastapi import APIRouter, FastAPI
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient

PUBLIC = {
    "/api/v1/health",
    "/api/v1/auth/login",
    "/api/v1/auth/callback",
    "/api/v1/auth/logout",
}


def all_routes(app: FastAPI) -> Iterator[tuple[str, str]]:
    """Give the method and the path of every route, also the ones without docs."""
    for route in iter_route_contexts(app.routes):
        assert route.path is not None, "A mounted app needs its own check."
        for method in (route.methods or set()) - {"HEAD", "OPTIONS"}:
            yield method, route.path


def check_access(app: FastAPI, client: TestClient, expected_status: int) -> None:
    for method, path in all_routes(app):
        assert path.startswith("/api/v1/"), f"{path} is outside /api/v1"
        if path not in PUBLIC:
            status = client.request(method, path).status_code
            assert status == expected_status, f"{method} {path} answered {status}"


def test_the_check_sees_the_routes(app: FastAPI) -> None:
    paths = {path for _, path in all_routes(app)}

    assert paths >= {*PUBLIC, "/api/v1/docs", "/api/v1/openapi.json"}


def test_signed_out_visitor_gets_401(app: FastAPI, client: TestClient) -> None:
    check_access(app, client, 401)


def test_other_account_gets_403(
    app: FastAPI, client: TestClient, google: FakeGoogle
) -> None:
    google.email = "someone.else@example.com"
    sign_in(client, google)

    check_access(app, client, 403)


@pytest.mark.parametrize("prefix", ["/api/v1", "/other"])
def test_the_check_finds_a_mistake(
    app: FastAPI, client: TestClient, prefix: str
) -> None:
    inner = APIRouter()

    @inner.post("/open")
    def open_route() -> None: ...

    outer = APIRouter(prefix=prefix)
    outer.include_router(inner)
    app.include_router(outer)

    with pytest.raises(AssertionError, match="/open"):
        check_access(app, client, 401)


def test_allowed_account_can_open_the_docs(
    client: TestClient, google: FakeGoogle
) -> None:
    sign_in(client, google)

    assert "/api/v1/openapi.json" in client.get("/api/v1/docs").text
    assert "/api/v1/health" in client.get("/api/v1/openapi.json").json()["paths"]
