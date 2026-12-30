import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "path", ["/api/v1/health", "/api/v1/overview", "/unknown", "/api/v1/auth/login"]
)
def test_every_response_has_the_headers(client: TestClient, path: str) -> None:
    headers = client.get(path).headers

    rules = headers["content-security-policy"].split("; ")
    assert "default-src 'self'" in rules
    assert "frame-ancestors 'none'" in rules
    # Nothing makes an exception for scripts or styles.
    assert "unsafe" not in headers["content-security-policy"]
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"


def test_api_docs_can_load_their_scripts(user: TestClient) -> None:
    headers = user.get("/api/v1/docs").headers.get_list("content-security-policy")

    assert len(headers) == 1
    assert "https://cdn.jsdelivr.net" in headers[0]
    assert "frame-ancestors 'none'" in headers[0]
