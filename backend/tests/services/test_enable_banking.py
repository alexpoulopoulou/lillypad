import logging
import time
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from email.utils import format_datetime
from typing import Any
from uuid import UUID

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
from backend.models.bank_data import BankTransaction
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

ACCOUNT = UUID("07cc67f4-45d6-494b-adac-09b5cbc7e2b5")
JANUARY = (date(2026, 1, 1), date(2026, 1, 31))


def make_client(
    answer: Callable[[httpx2.Request], httpx2.Response],
    waits: list[float] | None = None,
) -> EnableBankingClient:
    return EnableBankingClient(
        "app",
        PEM,
        "https://testserver/api/v1/bank/callback",
        transport=httpx2.MockTransport(answer),
        sleep=(waits if waits is not None else []).append,
    )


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


def balance(kind: str, amount: str, currency: str = "EUR") -> dict[str, Any]:
    return {
        "name": kind,
        "balance_type": kind,
        "balance_amount": {"currency": currency, "amount": amount},
    }


@pytest.mark.parametrize(
    ("balances", "expected"),
    [
        ([balance("ITAV", "9.00"), balance("CLBD", "1.23")], 1_23),
        ([balance("CLBD", "1.23"), balance("ITBD", "-0.5")], -50),
        ([balance("ITAV", "9.00")], 9_00),
        # An account with several currencies.
        ([balance("ITBD", "5", "USD"), balance("CLBD", "1234.56")], 1234_56),
    ],
)
def test_balance(balances: list[dict[str, Any]], expected: int) -> None:
    client = make_client(lambda _: httpx2.Response(200, json={"balances": balances}))

    assert client.get_balance(ACCOUNT) == expected


@pytest.mark.parametrize("balances", [[], [balance("ITBD", "5", "USD")]])
def test_no_balance_in_euros(balances: list[dict[str, Any]]) -> None:
    client = make_client(lambda _: httpx2.Response(200, json={"balances": balances}))

    with pytest.raises(BankConnectionError, match="no balance in euros"):
        client.get_balance(ACCOUNT)


def transaction(amount: str = "1.23", **values: Any) -> dict[str, Any]:
    return {
        "transaction_amount": {"currency": "EUR", "amount": amount},
        "credit_debit_indicator": "DBIT",
        "status": "BOOK",
        "booking_date": "2026-01-03",
    } | values


def fetch(*transactions: dict[str, Any]) -> list[BankTransaction]:
    body = {"transactions": list(transactions), "continuation_key": None}
    client = make_client(lambda _: httpx2.Response(200, json=body))
    return client.get_transactions(ACCOUNT, *JANUARY)


def test_transactions() -> None:
    sent = transaction(
        entry_reference="1",
        transaction_id="changes each time",
        creditor={"name": " Corner  Shop "},
        debtor={"name": "Me"},
        remittance_information=["Card 12", "Athens\x00"],
    )
    received = transaction(
        "2",
        credit_debit_indicator="CRDT",
        booking_date=None,
        value_date="2026-01-04",
        creditor={"name": "Me"},
        bank_transaction_code={"description": "Transfer"},
    )

    assert fetch(sent, received) == [
        BankTransaction("1", date(2026, 1, 3), -1_23, "Card 12 Athens", "Corner Shop"),
        BankTransaction(None, date(2026, 1, 4), 2_00, "Transfer", None),
    ]


def test_only_booked_transactions_in_euros() -> None:
    dollars = {"currency": "USD", "amount": "1"}

    assert (
        fetch(transaction(status="PDNG"), transaction(transaction_amount=dollars)) == []
    )


def test_transaction_without_a_date() -> None:
    with pytest.raises(BankConnectionError, match="without a date"):
        fetch(transaction(booking_date=None))


def test_every_page_is_read() -> None:
    pages: dict[str | None, Any] = {
        None: {"transactions": [transaction("1")], "continuation_key": "a"},
        # Empty, but not the last one.
        "a": {"transactions": [], "continuation_key": "b"},
        "b": {"transactions": [transaction("2")]},
    }

    def answer(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == f"/accounts/{ACCOUNT}/transactions"
        assert request.url.params["date_from"] == "2026-01-01"
        assert request.url.params["date_to"] == "2026-01-31"
        key = request.url.params.get("continuation_key")
        return httpx2.Response(200, json=pages[key])

    items = make_client(answer).get_transactions(ACCOUNT, *JANUARY)

    assert [item.amount for item in items] == [-1_00, -2_00]


def test_endless_pages_stop() -> None:
    page = {"transactions": [], "continuation_key": "same"}
    client = make_client(lambda _: httpx2.Response(200, json=page))

    with pytest.raises(BankConnectionError, match="too many pages"):
        client.get_transactions(ACCOUNT, *JANUARY)


def run(*answers: httpx2.Response | None) -> tuple[list[float], int]:
    """Read the banks with these answers, where `None` is a timeout.

    Returns:
        The waits between the attempts, and how many answers are left.
    """
    left = list(answers)
    waits: list[float] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        following = left.pop(0)
        if following is None:
            raise httpx2.ReadTimeout("Too slow.")
        return following

    make_client(answer, waits).list_banks("GR")
    return waits, len(left)


def success() -> httpx2.Response:
    return httpx2.Response(200, json={"aspsps": []})


def test_success_after_retries() -> None:
    limited = httpx2.Response(429, json={"error": "OTHER"})

    assert run(httpx2.Response(503), None, limited, success()) == ([1, 2, 4], 0)


def test_retry_after_is_respected() -> None:
    soon = format_datetime(datetime.now(UTC) + timedelta(seconds=20), usegmt=True)
    waits, _ = run(
        httpx2.Response(429, headers={"Retry-After": "7"}),
        httpx2.Response(503, headers={"Retry-After": soon}),
        httpx2.Response(503, headers={"Retry-After": "nonsense"}),
        success(),
    )

    assert waits[0] == 7
    assert 15 < waits[1] <= 20
    assert waits[2] == 4


def test_giving_up() -> None:
    waits: list[float] = []
    client = make_client(lambda _: httpx2.Response(502), waits)

    with pytest.raises(BankConnectionError, match="502"):
        client.list_banks("GR")

    assert waits == [1, 2, 4]


@pytest.mark.parametrize(
    "answer",
    [
        httpx2.Response(400, json={"error": "WRONG_REQUEST_PARAMETERS"}),
        httpx2.Response(401, json={"error": "EXPIRED_SESSION"}),
        # The limit of the bank for the whole day.
        httpx2.Response(429, json={"error": "ASPSP_RATE_LIMIT_EXCEEDED"}),
        httpx2.Response(429, headers={"Retry-After": "3600"}),
    ],
)
def test_these_are_not_retried(answer: httpx2.Response) -> None:
    waits: list[float] = []

    with pytest.raises(BankConnectionError):
        make_client(lambda _: answer, waits).list_banks("GR")

    assert waits == []
