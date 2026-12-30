import pytest
from fake_google import FakeGoogle, sign_in
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

from backend.api.deps import require_same_origin
from backend.api.main import create_private_router

UNSAFE = ["POST", "PUT", "PATCH", "DELETE"]


@pytest.fixture
def client() -> TestClient:
    router = APIRouter(dependencies=[Depends(require_same_origin)])

    @router.api_route("/items", methods=["GET", *UNSAFE])
    def handle() -> str:
        return "done"

    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


@pytest.mark.parametrize("method", UNSAFE)
@pytest.mark.parametrize("site", ["same-site", "cross-site", "unknown"])
def test_change_from_another_origin_is_refused(
    client: TestClient, method: str, site: str
) -> None:
    response = client.request(method, "/items", headers={"Sec-Fetch-Site": site})

    assert response.status_code == 403
    assert response.json()["detail"] == "The request came from another site."


@pytest.mark.parametrize("method", UNSAFE)
@pytest.mark.parametrize("headers", [{"Sec-Fetch-Site": "same-origin"}, {}])
def test_change_from_the_app_or_a_script_is_accepted(
    client: TestClient, method: str, headers: dict[str, str]
) -> None:
    assert client.request(method, "/items", headers=headers).status_code == 200


def test_reading_after_following_a_link_is_accepted(client: TestClient) -> None:
    response = client.get("/items", headers={"Sec-Fetch-Site": "cross-site"})

    assert response.status_code == 200


def test_private_routes_have_the_check(app: FastAPI, google: FakeGoogle) -> None:
    private = create_private_router()

    @private.post("/change")
    def change() -> str:
        return "done"

    app.include_router(private)
    client = TestClient(app, base_url="https://testserver", follow_redirects=False)
    sign_in(client, google)

    assert client.post("/change").status_code == 200
    refused = client.post("/change", headers={"Sec-Fetch-Site": "same-site"})
    assert refused.status_code == 403
