"""Saves a file in the Google Drive of the user."""

import base64
import hashlib
import json
import re
import secrets
from urllib.parse import urlencode

import httpx2

from backend.core.config import Settings
from backend.exceptions.sheet import SheetError, SheetReason

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/drive/v3/files"
# It only reaches the files that the app made itself.
SCOPE = "https://www.googleapis.com/auth/drive.file"
EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
GOOGLE_SHEET = "application/vnd.google-apps.spreadsheet"
TIMEOUT_SECONDS = 60


class GoogleDriveClient:
    """Saves Google Sheets. It never keeps the access that the user gives."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        """Create the client.

        Args:
            client_id: The ID of the Google OAuth client.
            client_secret: Its secret.
            redirect_uri: Where Google sends the user back to.
            transport: Sends the requests. The tests replace it.
        """
        self._client_id = client_id
        self._client_secret = client_secret
        self._redirect_uri = redirect_uri
        self._http = httpx2.Client(timeout=TIMEOUT_SECONDS, transport=transport)

    def close(self) -> None:
        """Close the connections."""
        self._http.close()

    def make_authorization_url(self, state: str, verifier: str, email: str) -> str:
        """Return the page where the user gives access.

        Args:
            state: A secret that comes back, to recognise the answer.
            verifier: A secret that only `get_token` gives to Google.
            email: The account to suggest.
        """
        digest = hashlib.sha256(verifier.encode()).digest()
        params = {
            "client_id": self._client_id,
            "redirect_uri": self._redirect_uri,
            "response_type": "code",
            "scope": SCOPE,
            "state": state,
            "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"=").decode(),
            "code_challenge_method": "S256",
            "login_hint": email,
        }
        return f"{AUTHORIZE_URL}?{urlencode(params)}"

    def get_token(self, code: str, verifier: str) -> str:
        """Return the token for the access that the user gave.

        Raises:
            SheetError: If Google doesn't give it, or not for Google Drive.
        """
        data = {
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "redirect_uri": self._redirect_uri,
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
        }
        answer = self._send(httpx2.Request("POST", TOKEN_URL, data=data))
        token = answer.get("access_token")
        if not isinstance(token, str):
            raise _unavailable("Google gave no token.")
        # The user can take the tick for Google Drive away.
        if SCOPE not in str(answer.get("scope", "")).split():
            raise SheetError(
                SheetReason.REFUSED, "The user gave no access to Google Drive."
            )
        return token

    def save_sheet(self, token: str, title: str, excel: bytes) -> str:
        """Save an Excel file as a new Google Sheet, and return its address.

        Raises:
            SheetError: If Google doesn't save it.
        """
        boundary = secrets.token_hex(16)
        metadata = json.dumps({"name": title, "mimeType": GOOGLE_SHEET})
        body = b"".join(
            [
                f"--{boundary}\r\n".encode(),
                b"Content-Type: application/json; charset=UTF-8\r\n\r\n",
                metadata.encode(),
                f"\r\n--{boundary}\r\nContent-Type: {EXCEL}\r\n\r\n".encode(),
                excel,
                f"\r\n--{boundary}--\r\n".encode(),
            ]
        )
        answer = self._send(
            httpx2.Request(
                "POST",
                UPLOAD_URL,
                params={"uploadType": "multipart", "fields": "id"},
                content=body,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": f"multipart/related; boundary={boundary}",
                },
            )
        )
        sheet_id = str(answer.get("id", ""))
        if not re.fullmatch(r"[\w-]+", sheet_id):
            raise _unavailable("Google gave no ID of the sheet.")
        return f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"

    def _send(self, request: httpx2.Request) -> dict[str, object]:
        """Send a request, and return the JSON object of the answer."""
        try:
            answer = self._http.send(request)
            body = answer.json()
        except httpx2.RequestError, ValueError:
            raise _unavailable("Google did not answer as expected.") from None
        if not answer.is_success:
            if "SERVICE_DISABLED" in answer.text or "accessNotConfigured" in (
                answer.text
            ):
                raise SheetError(
                    SheetReason.DISABLED,
                    "The Google Drive API is not enabled in the Google project.",
                )
            # Without the answer, which could hold the data of the user.
            raise _unavailable(f"Google answered with {answer.status_code}.")
        if not isinstance(body, dict):
            raise _unavailable("Google did not answer as expected.")
        return body


def _unavailable(message: str) -> SheetError:
    return SheetError(SheetReason.UNAVAILABLE, message)


def create_drive_client(
    settings: Settings, transport: httpx2.BaseTransport | None = None
) -> GoogleDriveClient:
    """Create the client, with the same Google OAuth client as the sign-in."""
    return GoogleDriveClient(
        settings.google_client_id,
        settings.google_client_secret.get_secret_value(),
        settings.google_redirect_uri.removesuffix("/auth/callback")
        + "/sheets/callback",
        transport,
    )
