"""The account that is signed in."""

from fastapi.testclient import TestClient


def test_returns_the_email(user: TestClient) -> None:
    assert user.get("/api/v1/user").json() == {"email": "me@example.com"}


def test_needs_a_sign_in(client: TestClient) -> None:
    assert client.get("/api/v1/user").status_code == 401
