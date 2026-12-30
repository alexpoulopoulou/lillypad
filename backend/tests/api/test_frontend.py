from pathlib import Path

import pytest
from fake_google import FakeGoogle
from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app

START_PAGE = "<title>Lillypad</title>"


@pytest.fixture
def build(tmp_path: Path) -> Path:
    """Make a folder like the one of the built frontend."""
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text(START_PAGE)
    (folder / "favicon.svg").write_text("<svg/>")
    (folder / "assets" / "index-abc123.js").write_text("start()")
    (tmp_path / "secret.txt").write_text("hidden")
    return folder


@pytest.fixture
def client(settings: Settings, build: Path) -> TestClient:
    settings = settings.model_copy(update={"frontend_dir": build})
    return TestClient(create_app(settings, google_transport=FakeGoogle()))


@pytest.mark.parametrize(
    "path", ["/", "/index.html", "/login", "/settings/accounts?linked=true"]
)
def test_every_screen_gets_the_start_page(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert (response.status_code, response.text) == (200, START_PAGE)
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["cache-control"] == "no-store"


def test_file_with_a_hash_is_kept_for_a_long_time(client: TestClient) -> None:
    response = client.get("/assets/index-abc123.js")

    assert (response.status_code, response.text) == (200, "start()")
    assert "javascript" in response.headers["content-type"]
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"


def test_file_without_a_hash_is_checked_again(client: TestClient) -> None:
    assert client.get("/favicon.svg").headers["cache-control"] == "no-cache"


@pytest.mark.parametrize(
    "path", ["/assets/index-old.js", "/robots.txt", "/%2e%2e/secret.txt"]
)
def test_missing_file(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 404
    assert "hidden" not in response.text


@pytest.mark.parametrize("path", ["/api", "/api/v1/unknown", "/api/v2/health"])
def test_unknown_api_address(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found", "errors": []}


def test_api_still_works(client: TestClient) -> None:
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    # It is still private.
    assert client.get("/api/v1/overview").status_code == 401


def test_app_works_without_the_frontend(settings: Settings) -> None:
    client = TestClient(create_app(settings, google_transport=FakeGoogle()))

    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/").status_code == 404
