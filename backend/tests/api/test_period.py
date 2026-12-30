from dataclasses import replace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.api.deps import PeriodDep
from backend.models import AppSettings
from backend.repositories.setting import SettingRepository
from backend.services.settings import SettingsService


@pytest.fixture
def client(app: FastAPI, client: TestClient) -> TestClient:
    @app.get("/period")
    def show(period: PeriodDep) -> list[str]:
        return [str(period.first_day), str(period.last_day)]

    return client


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("", ["2026-03-10", "2026-04-09"]),
        ("period=this_month", ["2026-03-10", "2026-04-09"]),
        ("period=last_month", ["2026-02-10", "2026-03-09"]),
        ("period=year_to_date", ["2026-01-10", "2026-03-20"]),
        ("from=2025-05-01&to=2025-05-01", ["2025-05-01", "2025-05-01"]),
    ],
)
def test_period_is_read(client: TestClient, query: str, expected: list[str]) -> None:
    assert client.get(f"/period?{query}").json() == expected


def test_presets_use_the_saved_start_day(client: TestClient, session: Session) -> None:
    service = SettingsService(session, SettingRepository(session))
    service.save(replace(AppSettings(), month_start_day=1))

    assert client.get("/period").json() == ["2026-03-01", "2026-03-31"]


@pytest.mark.parametrize(
    ("query", "message"),
    [
        ("from=2026-01-02&to=2026-01-01", "ends before it starts"),
        ("from=2026-01-02", "both the first and the last day"),
        ("to=2026-01-02", "both the first and the last day"),
        ("period=this_month&from=2026-01-01&to=2026-01-02", "not both"),
        ("period=next_month", "not valid"),
        ("from=yesterday&to=2026-01-02", "not valid"),
        ("from=0001-01-01&to=2026-01-02", "not valid"),
        ("from=2026-01-01&to=9999-12-31", "not valid"),
    ],
)
def test_wrong_period_is_refused(client: TestClient, query: str, message: str) -> None:
    response = client.get(f"/period?{query}")

    assert response.status_code == 422
    assert message in response.json()["detail"]
