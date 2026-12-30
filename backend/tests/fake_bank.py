"""A fake Enable Banking, so the tests can link and read a bank."""

import json
from typing import Any
from uuid import uuid4

import httpx2
from fastapi.testclient import TestClient
from joserfc import jwt
from joserfc.jwk import RSAKey

KEY = RSAKey.generate_key(2048)
PRIVATE_KEY = KEY.as_pem(private=True).decode()
SIGN_IN_URL = "https://bank.example.com/sign-in"


class FakeEnableBanking(httpx2.MockTransport):
    """Answers the requests that the app sends to Enable Banking.

    Attributes:
        links: The body of every request to link a bank.
        accounts: The accounts that the user shares.
        error: The error code to answer every request with, if there is one.
    """

    def __init__(self) -> None:
        super().__init__(self._answer)
        self.links: list[dict[str, Any]] = []
        self.accounts = [make_account_data("one")]
        self.error: str | None = None
        self._codes: dict[str, dict[str, Any]] = {}

    def approve(self) -> dict[str, str]:
        """Give consent for the last link, and return what the bank sends back."""
        link = self.links[-1]
        code = f"code-{len(self._codes)}"
        self._codes[code] = link
        return {"code": code, "state": link["state"]}

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        token = request.headers["Authorization"].removeprefix("Bearer ")
        jwt.decode(token, KEY, algorithms=["RS256"])
        if self.error is not None:
            return _fail(self.error)
        path = request.url.path
        if path == "/aspsps":
            return self._list_banks(request.url.params["country"])
        if path == "/auth":
            body = json.loads(request.content)
            self.links.append(body)
            url = f"{SIGN_IN_URL}?link={len(self.links)}"
            return httpx2.Response(200, json={"url": url})
        if path == "/sessions":
            return self._create_session(json.loads(request.content)["code"])
        return httpx2.Response(404)

    def _create_session(self, code: str) -> httpx2.Response:
        link = self._codes.get(code)
        if link is None:
            return _fail("WRONG_AUTHORIZATION_CODE")
        body = {
            "session_id": f"session-{uuid4()}",
            # The IDs of the accounts are new in every session.
            "accounts": [item | {"uid": str(uuid4())} for item in self.accounts],
            "aspsp": link["aspsp"],
            "psu_type": link["psu_type"],
            "access": {"valid_until": link["access"]["valid_until"]},
        }
        return httpx2.Response(200, json=body)

    def _list_banks(self, country: str) -> httpx2.Response:
        names = {"First Bank": 180, "Short Bank": 90} if country == "GR" else {}
        banks = [
            {
                "name": name,
                "country": country,
                "psu_types": ["personal", "business"],
                "maximum_consent_validity": days * 24 * 60 * 60,
            }
            for name, days in names.items()
        ]
        return httpx2.Response(200, json={"aspsps": banks})


def _fail(code: str) -> httpx2.Response:
    return httpx2.Response(400, json={"message": "Test", "error": code})


def make_account_data(identification_hash: str, **values: Any) -> dict[str, Any]:
    return {
        "identification_hash": identification_hash,
        "currency": "EUR",
        "name": "Name of the holder",
        "details": "Everyday",
        "account_id": {"iban": "GR0000000000000001234"},
    } | values


def link_bank(client: TestClient, bank: FakeEnableBanking, **new: str) -> None:
    """Link a bank to the app, from start to end."""
    start = client.post("/api/v1/bank/link", json={"bank": "First Bank"} | new)
    assert start.status_code == 200, start.text
    end = client.get("/api/v1/bank/callback", params=bank.approve())
    assert end.status_code == 303, end.text
