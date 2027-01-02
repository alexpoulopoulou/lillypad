"""A fake Google, so the tests can sign in without a real client."""

import base64
import hashlib
import time
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx2
from fastapi.testclient import TestClient
from joserfc import jwt
from joserfc.jwk import RSAKey

ISSUER = "https://accounts.google.com"
AUTHORIZE_URL = f"{ISSUER}/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/drive/v3/files"
KEYS_URL = "https://www.googleapis.com/oauth2/v3/certs"

SIGNING_KEY = RSAKey.generate_key(2048, {"kid": "1", "use": "sig", "alg": "RS256"})


class FakeGoogle(httpx2.MockTransport):
    """Answers the requests that the app sends to Google.

    Attributes:
        email: The email address of the account that signs in.
        email_verified: If Google verified that address.
        drive_scope: The access that the user gives when the app asks for Drive.
        uploads: The body of every file that was saved in Drive.
        drive_error: The status and the body to refuse a file with, if any.
    """

    def __init__(self) -> None:
        super().__init__(self._answer)
        self.email = "me@example.com"
        self.email_verified = True
        self.drive_scope = "https://www.googleapis.com/auth/drive.file"
        self.uploads: list[bytes] = []
        self.drive_error: tuple[int, dict[str, Any]] | None = None
        self._sign_ins: dict[str, dict[str, str]] = {}

    def approve(self, authorization_url: str) -> str:
        """Sign in at Google, and return the URL that Google sends the user to."""
        assert authorization_url.startswith(AUTHORIZE_URL)
        query = parse_qs(urlsplit(authorization_url).query)
        params = {key: values[0] for key, values in query.items()}
        code = f"code-{len(self._sign_ins)}"
        self._sign_ins[code] = params
        answer = urlencode({"code": code, "state": params["state"]})
        return f"{params['redirect_uri']}?{answer}"

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        url = str(request.url)
        if url == f"{ISSUER}/.well-known/openid-configuration":
            return httpx2.Response(200, json=self._metadata())
        if url == KEYS_URL:
            keys = [SIGNING_KEY.as_dict(private=False)]
            return httpx2.Response(200, json={"keys": keys})
        if url == TOKEN_URL:
            data = parse_qs(request.content.decode())
            sign_in = self._sign_ins.pop(data["code"][0])
            _check_verifier(sign_in, data["code_verifier"][0])
            if "nonce" not in sign_in:
                body = {"access_token": "drive-token", "scope": self.drive_scope}
                return httpx2.Response(200, json=body)
            return httpx2.Response(200, json=self._tokens(sign_in))
        if url.startswith(UPLOAD_URL):
            assert request.headers["Authorization"] == "Bearer drive-token"
            if self.drive_error is not None:
                status, error = self.drive_error
                return httpx2.Response(status, json=error)
            self.uploads.append(request.content)
            return httpx2.Response(200, json={"id": f"sheet-{len(self.uploads)}"})
        return httpx2.Response(404)

    def _metadata(self) -> dict[str, Any]:
        return {
            "issuer": ISSUER,
            "authorization_endpoint": AUTHORIZE_URL,
            "token_endpoint": TOKEN_URL,
            "jwks_uri": KEYS_URL,
            "id_token_signing_alg_values_supported": ["RS256"],
        }

    def _tokens(self, sign_in: dict[str, str]) -> dict[str, Any]:
        now = int(time.time())
        claims = {
            "iss": ISSUER,
            "sub": f"id-of-{self.email}",
            "aud": sign_in["client_id"],
            "exp": now + 300,
            "iat": now,
            "nonce": sign_in["nonce"],
            "email": self.email,
            "email_verified": self.email_verified,
            "name": "Test User",
        }
        id_token = jwt.encode({"alg": "RS256", "kid": "1"}, claims, SIGNING_KEY)
        return {"access_token": "token", "token_type": "Bearer", "id_token": id_token}


def _check_verifier(sign_in: dict[str, str], verifier: str) -> None:
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    assert sign_in["code_challenge"] == challenge


def sign_in(client: TestClient, google: FakeGoogle) -> None:
    """Sign the account of the fake Google in to the app."""
    login = client.get("/api/v1/auth/login")
    assert login.status_code == 302
    callback = client.get(google.approve(login.headers["location"]))
    assert callback.status_code == 303
    assert callback.headers["location"] == "/"
