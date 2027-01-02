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
        closed: The ID of every session that was ended.
        accounts: The accounts that the user shares.
        balances: The balance of each account, by identification hash.
        transactions: The same for its transactions.
        errors: The same for the error code to answer with.
        periods: The days of every request for transactions.
        error: The error code to answer every request with, if there is one.
    """

    def __init__(self) -> None:
        super().__init__(self._answer)
        self.links: list[dict[str, Any]] = []
        self.closed: list[str] = []
        self.accounts = [make_account_data("one")]
        self.error: str | None = None
        self.balances: dict[str, str] = {}
        self.transactions: dict[str, list[dict[str, Any]]] = {}
        self.errors: dict[str, str] = {}
        self.periods: list[tuple[str, str]] = []
        self._hashes: dict[str, str] = {}
        self._codes: dict[str, dict[str, Any]] = {}

    def approve(self) -> dict[str, str]:
        """Give consent for the last link, and return what the bank sends back."""
        link = self.links[-1]
        code = f"code-{len(self._codes)}"
        self._codes[code] = link
        return {"code": code, "state": link["state"]}

    def open_account(self, identification_hash: str) -> str:
        """Return a new ID to read an account with."""
        uid = str(uuid4())
        self._hashes[uid] = identification_hash
        return uid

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
        if path.startswith("/sessions/") and request.method == "DELETE":
            self.closed.append(path.removeprefix("/sessions/"))
            return httpx2.Response(200, json={"message": "OK"})
        if path.startswith("/accounts/"):
            return self._read_account(request)
        return httpx2.Response(404)

    def _create_session(self, code: str) -> httpx2.Response:
        link = self._codes.get(code)
        if link is None:
            return _fail("WRONG_AUTHORIZATION_CODE")
        body = {
            "session_id": f"session-{uuid4()}",
            # The IDs of the accounts are new in every session.
            "accounts": [
                item | {"uid": self.open_account(item["identification_hash"])}
                for item in self.accounts
            ],
            "aspsp": link["aspsp"],
            "psu_type": link["psu_type"],
            "access": {"valid_until": link["access"]["valid_until"]},
        }
        return httpx2.Response(200, json=body)

    def _read_account(self, request: httpx2.Request) -> httpx2.Response:
        _, _, uid, data = request.url.path.split("/")
        name = self._hashes[uid]
        if name in self.errors:
            return _fail(self.errors[name])
        if data == "balances":
            amount = {"currency": "EUR", "amount": self.balances.get(name, "0")}
            balance = {"balance_type": "CLBD", "balance_amount": amount}
            return httpx2.Response(200, json={"balances": [balance]})
        first, last = (request.url.params[key] for key in ("date_from", "date_to"))
        self.periods.append((first, last))
        items = [
            item
            for item in self.transactions.get(name, [])
            if first <= item["booking_date"] <= last
        ]
        return httpx2.Response(200, json={"transactions": items})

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


def link_bank(client: TestClient, bank: FakeEnableBanking, /, **new: str) -> None:
    """Link a bank to the app, from start to end."""
    start = client.post("/api/v1/bank/link", json={"bank": "First Bank"} | new)
    assert start.status_code == 200, start.text
    end = client.get("/api/v1/bank/callback", params=bank.approve())
    assert end.headers["location"].endswith("?linked=true"), end.text


def make_transaction_data(
    day: str, amount: str, reference: str | None = None, text: str = "Card"
) -> dict[str, Any]:
    """Make a transaction. An amount below zero is money that went out."""
    return {
        "entry_reference": reference,
        "transaction_amount": {"currency": "EUR", "amount": amount.lstrip("-")},
        "credit_debit_indicator": "DBIT" if amount.startswith("-") else "CRDT",
        "status": "BOOK",
        "booking_date": day,
        "remittance_information": [text],
    }
