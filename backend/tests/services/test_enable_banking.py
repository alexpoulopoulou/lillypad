import logging
import time
from collections.abc import Callable
from typing import Any

import httpx2
import pytest
from joserfc import jwt
from joserfc.jwk import RSAKey

from backend.exceptions import (
    BankConnectionError,
    BankConsentEndedError,
    BankRateLimitError,
    ServiceError,
)
from backend.services.enable_banking import EnableBankingClient

KEY = RSAKey.generate_key(2048)
PEM = KEY.as_pem(private=True).decode()
BANK = {
    "name": "Test Bank",
    "country": "GR",
    "psu_types": ["personal"],
    "maximum_consent_validity": 86400,
    "beta": False,
}


def make_client(
    answer: Callable[[httpx2.Request], httpx2.Response],
) -> EnableBankingClient:
    return EnableBankingClient("app", PEM, transport=httpx2.MockTransport(answer))


def test_requests_are_signed() -> None:
    requests: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"aspsps": [BANK]})

    banks = make_client(answer).list_banks("GR")

    assert [bank.name for bank in banks] == ["Test Bank"]
    assert str(requests[0].url) == "https://api.enablebanking.com/aspsps?country=GR"
    kind, _, encoded = requests[0].headers["Authorization"].partition(" ")
    token = jwt.decode(encoded, KEY, algorithms=["RS256"])
    assert kind == "Bearer"
    assert token.header == {"typ": "JWT", "alg": "RS256", "kid": "app"}
    issued = token.claims["iat"]
    assert abs(issued - time.time()) < 5
    assert token.claims == {
        "iss": "enablebanking.com",
        "aud": "api.enablebanking.com",
        "iat": issued,
        "exp": issued + 300,
    }


@pytest.mark.parametrize(
    ("status", "body", "expected", "message"),
    [
        (401, {"error": "EXPIRED_SESSION"}, BankConsentEndedError, "Link it again"),
        (429, {"error": "ASPSP_RATE_LIMIT_EXCEEDED"}, BankRateLimitError, "6 hours"),
        (400, {"error": "WRONG_ASPSP_PROVIDED"}, BankConnectionError, "WRONG_ASPSP"),
        (400, {"error": "ASPSP_PSU_ACTION_REQUIRED"}, BankConnectionError, "own app"),
        (403, {"error": "secret payload"}, BankConnectionError, "403"),
        (403, ["secret payload"], BankConnectionError, "403"),
        (200, {"aspsps": "secret payload"}, BankConnectionError, "understand"),
    ],
)
def test_errors(
    status: int, body: Any, expected: type[ServiceError], message: str
) -> None:
    client = make_client(lambda _: httpx2.Response(status, json=body))

    with pytest.raises(expected, match=message) as error:
        client.list_banks("GR")

    assert "secret" not in str(error.value)
    assert error.value.__cause__ is None


def test_no_answer() -> None:
    def fail(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("No network.")

    with pytest.raises(BankConnectionError, match="did not answer"):
        make_client(fail).list_banks("GR")


def test_nothing_secret_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    tokens: list[str] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        tokens.append(request.headers["Authorization"].removeprefix("Bearer "))
        return httpx2.Response(200, json={"aspsps": [BANK]})

    make_client(answer).list_banks("GR")

    assert tokens[0] not in caplog.text
    assert "Test Bank" not in caplog.text
    assert PEM.splitlines()[1] not in caplog.text
