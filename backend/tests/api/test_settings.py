import pytest
from fastapi.testclient import TestClient

URL = "/api/v1/settings"
DEFAULTS = {
    "income_tax_rate_bp": 2200,
    "tax_prepayment_rate_bp": 4000,
    "runway_months": 6,
    "month_start_day": 10,
}


def test_read_and_change(user: TestClient) -> None:
    new = {
        "income_tax_rate_bp": 0,
        "tax_prepayment_rate_bp": 10_000,
        "runway_months": 12,
        "month_start_day": 28,
    }
    assert user.get(URL).json() == DEFAULTS

    response = user.put(URL, json=new)

    assert (response.status_code, response.json()) == (200, new)
    assert user.get(URL).json() == new


def test_new_start_day_changes_the_current_period(user: TestClient) -> None:
    def period() -> tuple[str, str]:
        body = user.get("/api/v1/overview").json()["period"]
        return body["first_day"], body["last_day"]

    # Today is 20 March 2026.
    assert period() == ("2026-03-10", "2026-04-09")

    user.put(URL, json=DEFAULTS | {"month_start_day": 25})

    assert period() == ("2026-02-25", "2026-03-24")


@pytest.mark.parametrize(
    "wrong",
    [
        {"month_start_day": 0},
        {"month_start_day": 29},
        {"runway_months": 0},
        {"runway_months": 61},
        {"income_tax_rate_bp": -1},
        {"income_tax_rate_bp": 10_001},
        {"tax_prepayment_rate_bp": 10_001},
        {"month_start_day": None},
        {"language": 1},
    ],
)
def test_wrong_values_are_refused(user: TestClient, wrong: dict[str, object]) -> None:
    changed = DEFAULTS | {"runway_months": 3} | wrong

    assert user.put(URL, json=changed).status_code == 422
    assert user.get(URL).json() == DEFAULTS


def test_change_needs_every_setting(user: TestClient) -> None:
    assert user.put(URL, json={"runway_months": 3}).status_code == 422
