from datetime import UTC, datetime, timedelta

import pytest
from fake_bank import FakeEnableBanking
from fake_google import FakeGoogle, sign_in
from fastapi.testclient import TestClient
from sqlalchemy import Connection, select
from sqlalchemy.orm import Session

from backend.api.deps import get_session
from backend.core.config import Settings
from backend.main import create_app
from backend.models import BankLink

URL = "/api/v1/bank"
NOW = datetime(2026, 3, 20, 12, tzinfo=UTC)


def test_list_banks(user: TestClient) -> None:
    kinds = ["personal", "business"]

    assert user.get(f"{URL}/banks").json() == [
        {"name": "First Bank", "country": "GR", "psu_types": kinds},
        {"name": "Short Bank", "country": "GR", "psu_types": kinds},
    ]
    assert user.get(f"{URL}/banks", params={"country": "FI"}).json() == []


def test_start(user: TestClient, session: Session, bank: FakeEnableBanking) -> None:
    old = BankLink(state="old", expires_at=NOW)
    session.add(old)
    session.commit()

    new = {"bank": "First Bank", "customer_type": "business"}
    response = user.post(f"{URL}/link", json=new)

    assert response.status_code == 200
    assert response.json() == {"url": "https://bank.example.com/sign-in?link=1"}
    # The expired link is gone.
    link = session.scalars(select(BankLink)).one()
    assert link.expires_at == NOW + timedelta(hours=1)
    assert len(link.state) >= 43
    assert bank.links == [
        {
            "access": {
                "valid_until": (NOW + timedelta(days=180)).isoformat(),
                "balances": True,
                "transactions": True,
            },
            "aspsp": {"name": "First Bank", "country": "GR"},
            "psu_type": "business",
            "state": link.state,
            "redirect_url": "https://testserver/api/v1/bank/callback",
        }
    ]


def test_every_link_has_its_own_state(
    user: TestClient, bank: FakeEnableBanking
) -> None:
    for _ in range(2):
        user.post(f"{URL}/link", json={"bank": "Short Bank"})

    first, second = bank.links
    assert first["state"] != second["state"]
    # This bank allows a shorter consent.
    valid_until = (NOW + timedelta(days=90)).isoformat()
    assert first["access"]["valid_until"] == valid_until


@pytest.mark.parametrize(
    "new", [{"bank": "Other Bank"}, {"bank": "First Bank", "country": "gr"}, {}]
)
def test_wrong_bank(
    user: TestClient, bank: FakeEnableBanking, new: dict[str, str]
) -> None:
    assert user.post(f"{URL}/link", json=new).status_code == 422
    assert bank.links == []


def test_error_of_enable_banking(
    user: TestClient, session: Session, bank: FakeEnableBanking
) -> None:
    bank.error = "ACCESS_DENIED"

    response = user.post(f"{URL}/link", json={"bank": "First Bank"})

    assert response.status_code == 502
    assert "ACCESS_DENIED" in response.json()["detail"]
    assert session.scalars(select(BankLink)).all() == []


def test_not_set_up(
    settings: Settings, google: FakeGoogle, connection: Connection
) -> None:
    without_bank = settings.model_copy(
        update={
            "enable_banking_app_id": None,
            "enable_banking_private_key": None,
            "enable_banking_redirect_uri": None,
        }
    )
    app = create_app(without_bank, google_transport=google)
    app.dependency_overrides[get_session] = lambda: Session(connection)
    client = TestClient(app, base_url="https://testserver", follow_redirects=False)
    sign_in(client, google)

    response = client.get(f"{URL}/banks")

    assert response.status_code == 503
    assert response.json()["detail"] == "Bank linking is not set up on the server."
