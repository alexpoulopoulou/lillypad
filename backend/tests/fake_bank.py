"""A fake Enable Banking, so the tests can link and read a bank."""

import json
from typing import Any

import httpx2
from joserfc import jwt
from joserfc.jwk import RSAKey

KEY = RSAKey.generate_key(2048)
PRIVATE_KEY = KEY.as_pem(private=True).decode()
SIGN_IN_URL = "https://bank.example.com/sign-in"


class FakeEnableBanking(httpx2.MockTransport):
    """Answers the requests that the app sends to Enable Banking.

    Attributes:
        links: The body of every request to link a bank.
        error: The error code to answer every request with, if there is one.
    """

    def __init__(self) -> None:
        super().__init__(self._answer)
        self.links: list[dict[str, Any]] = []
        self.error: str | None = None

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
        return httpx2.Response(404)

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
