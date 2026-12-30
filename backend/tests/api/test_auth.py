import logging
from typing import Annotated
from urllib.parse import parse_qs, urlsplit

import httpx2
import pytest
from fake_google import FakeGoogle, sign_in
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from fastgate import User, current_user

from backend.api.deps import AllowedUserDep
from backend.core.config import Settings
from backend.main import create_app


@pytest.fixture
def app(app: FastAPI) -> FastAPI:
    @app.get("/whoami")
    def whoami(user: Annotated[User, Depends(current_user)]) -> str | None:
        return user.email

    @app.get("/private")
    def private(user: AllowedUserDep) -> str | None:
        return user.email

    return app


def test_user_can_sign_in_and_out(
    client: TestClient, google: FakeGoogle, caplog: pytest.LogCaptureFixture
) -> None:
    assert client.get("/whoami").status_code == 401

    sign_in(client, google)
    assert client.get("/whoami").json() == google.email

    assert client.post("/api/v1/auth/logout").status_code == 303
    assert client.get("/whoami").status_code == 401
    # fastgate logs an error when it cannot find its own routes in the app.
    assert [r for r in caplog.records if r.levelno >= logging.WARNING] == []


def test_google_asks_which_account_to_use(client: TestClient) -> None:
    login = client.get("/api/v1/auth/login")

    query = parse_qs(urlsplit(login.headers["location"]).query)
    assert query["prompt"] == ["select_account"]


def test_session_cookie_is_protected(client: TestClient, google: FakeGoogle) -> None:
    login = client.get("/api/v1/auth/login")
    callback = client.get(google.approve(login.headers["location"]))

    cookies = callback.headers.get_list("set-cookie")
    session = next(cookie for cookie in cookies if "session" in cookie.split("=")[0])
    assert session.startswith("__Host-")
    for flag in ("httponly", "secure", "samesite=lax"):
        assert flag in session.lower()


def test_expired_sign_in_returns_to_the_sign_in_page(client: TestClient) -> None:
    # The browser no longer has the cookie of the sign-in.
    response = client.get("/api/v1/auth/callback?code=code&state=forged")

    assert response.status_code == 303
    assert response.headers["location"] == "/login?error=failed"


def test_cancelled_sign_in_returns_to_the_sign_in_page(client: TestClient) -> None:
    login = client.get("/api/v1/auth/login")
    state = parse_qs(urlsplit(login.headers["location"]).query)["state"][0]

    response = client.get(
        "/api/v1/auth/callback",
        params={
            "error": "access_denied",
            "error_description": "From Google",
            "state": state,
        },
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/login?error=cancelled"


def test_unavailable_google_returns_to_the_sign_in_page(settings: Settings) -> None:
    def fail(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("No connection.", request=request)

    app = create_app(settings, google_transport=httpx2.MockTransport(fail))
    client = TestClient(app, follow_redirects=False)

    response = client.get("/api/v1/auth/login")

    assert response.status_code == 303
    assert response.headers["location"] == "/login?error=unavailable"


def test_sign_in_works_over_http_in_development(
    settings: Settings, google: FakeGoogle
) -> None:
    url = "http://localhost:8000"
    local = settings.model_copy(
        update={"google_redirect_uri": f"{url}/api/v1/auth/callback"}
    )
    app = create_app(local, google_transport=google)
    client = TestClient(app, base_url=url, follow_redirects=False)

    sign_in(client, google)


def test_allowed_account_has_access(client: TestClient, google: FakeGoogle) -> None:
    google.email = "Me@Example.com"
    sign_in(client, google)

    assert client.get("/private").status_code == 200


def test_signed_out_visitor_has_no_access(client: TestClient) -> None:
    assert client.get("/private").status_code == 401


def test_other_account_has_no_access(client: TestClient, google: FakeGoogle) -> None:
    google.email = "someone.else@example.com"
    sign_in(client, google)

    response = client.get("/private")

    assert response.status_code == 403
    assert response.json()["detail"] == "This account can't use the app."


def test_unverified_email_has_no_access(client: TestClient, google: FakeGoogle) -> None:
    google.email_verified = False
    sign_in(client, google)

    assert client.get("/private").status_code == 403
