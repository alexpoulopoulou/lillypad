"""Getting access to Google Drive, and saving a sheet there."""

from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx2
import pytest
from conftest import NOW
from fake_google import FakeGoogle
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.deps import get_now

URL = "/api/v1/sheets"
PAGE = "/settings/account"


def start(user: TestClient, **filters: str) -> str:
    response = user.post(f"{URL}/start", json=filters)
    assert response.status_code == 200, response.text
    return str(response.json()["url"])


def finish(user: TestClient, address: str) -> str:
    response = user.get(address)
    assert response.status_code == 303
    return str(response.headers["location"])


def test_saves_a_sheet_and_opens_it(user: TestClient, google: FakeGoogle) -> None:
    url = start(user, **{"from": "2026-01-01", "scope": "business"})
    query = parse_qs(urlsplit(url).query)
    assert query["scope"] == ["https://www.googleapis.com/auth/drive.file"]
    assert query["login_hint"] == ["me@example.com"]

    address = finish(user, google.approve(url))

    assert address == "https://docs.google.com/spreadsheets/d/sheet-1/edit"
    [upload] = google.uploads
    title = b"Lillypad transactions, saved 2026-03-20, from 2026-01-01, business"
    assert title in upload
    assert b"application/vnd.google-apps.spreadsheet" in upload
    # The user stays signed in.
    assert user.get("/api/v1/user").status_code == 200


def test_an_answer_counts_only_once(user: TestClient, google: FakeGoogle) -> None:
    answer = google.approve(start(user))
    finish(user, answer)

    assert finish(user, answer) == f"{PAGE}?error=expired"
    assert len(google.uploads) == 1


def test_refuses_another_state(user: TestClient, google: FakeGoogle) -> None:
    answer = google.approve(start(user))

    other = httpx2.URL(answer).copy_set_param("state", "é")
    assert finish(user, str(other)) == f"{PAGE}?error=expired"
    assert google.uploads == []


def test_refuses_a_late_answer(
    user: TestClient, app: FastAPI, google: FakeGoogle
) -> None:
    answer = google.approve(start(user))
    app.dependency_overrides[get_now] = lambda: NOW + timedelta(minutes=11)

    assert finish(user, answer) == f"{PAGE}?error=expired"


def test_says_when_the_user_refuses(user: TestClient, google: FakeGoogle) -> None:
    state = parse_qs(urlsplit(start(user)).query)["state"][0]
    params = f"error=access_denied&state={state}"
    assert finish(user, f"{URL}/callback?{params}") == f"{PAGE}?error=refused"

    google.drive_scope = "openid"
    assert finish(user, google.approve(start(user))) == f"{PAGE}?error=refused"
    assert google.uploads == []


@pytest.mark.parametrize(
    ("status", "body", "reason"),
    [
        (403, {"error": {"errors": [{"reason": "accessNotConfigured"}]}}, "disabled"),
        (403, {"error": {"details": [{"reason": "SERVICE_DISABLED"}]}}, "disabled"),
        (500, {}, "unavailable"),
        (200, {"id": "../evil"}, "unavailable"),
    ],
)
def test_says_why_google_saved_nothing(
    user: TestClient,
    google: FakeGoogle,
    status: int,
    body: dict[str, Any],
    reason: str,
) -> None:
    google.drive_error = (status, body)

    assert finish(user, google.approve(start(user))) == f"{PAGE}?error={reason}"


def test_needs_a_sign_in(client: TestClient) -> None:
    assert client.post(f"{URL}/start", json={}).status_code == 401
    assert client.get(f"{URL}/callback?state=a&code=b").status_code == 401
