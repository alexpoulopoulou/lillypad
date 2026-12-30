import logging
from typing import Annotated

import pytest
from fake_google import FakeGoogle
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from fastgate import User, current_user

from backend.core.config import Settings
from backend.main import create_app


@pytest.fixture
def app(app: FastAPI) -> FastAPI:
    @app.get("/whoami")
    def whoami(user: Annotated[User, Depends(current_user)]) -> str | None:
        return user.email

    return app


def sign_in(client: TestClient, google: FakeGoogle) -> None:
    login = client.get("/api/v1/auth/login")
    assert login.status_code == 302
    callback = client.get(google.approve(login.headers["location"]))
    assert callback.status_code == 303
    assert callback.headers["location"] == "/"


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


def test_session_cookie_is_protected(client: TestClient, google: FakeGoogle) -> None:
    login = client.get("/api/v1/auth/login")
    callback = client.get(google.approve(login.headers["location"]))

    cookies = callback.headers.get_list("set-cookie")
    session = next(cookie for cookie in cookies if "session" in cookie.split("=")[0])
    assert session.startswith("__Host-")
    for flag in ("httponly", "secure", "samesite=lax"):
        assert flag in session.lower()


def test_callback_without_a_started_sign_in_is_refused(client: TestClient) -> None:
    response = client.get("/api/v1/auth/callback?code=code&state=forged")

    assert response.status_code == 400
    assert "no values of a sign-in in progress" in response.json()["detail"]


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
