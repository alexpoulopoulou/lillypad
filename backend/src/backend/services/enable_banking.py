"""Reads bank accounts through Enable Banking: https://enablebanking.com/docs/api/.

The requests carry a token, and the answers hold financial data. None of it may
get into a log or an error message.
"""

import re
import time
from collections.abc import Mapping
from datetime import date
from uuid import UUID

import httpx2
from joserfc import jwt
from joserfc.jwk import RSAKey
from pydantic import ValidationError

from backend.exceptions import (
    BankConnectionError,
    BankConsentEndedError,
    BankRateLimitError,
)
from backend.models.bank_data import (
    BalanceList,
    Bank,
    BankData,
    BankList,
    BankTransaction,
    TransactionData,
    TransactionPageData,
)

API_URL = "https://api.enablebanking.com"
TOKEN_SECONDS = 300
TIMEOUT_SECONDS = 30

# Every total of the app is in euros.
CURRENCY = "EUR"
# The balance to use, best first. The app only has booked transactions, so a
# balance with only those comes before one with pending payments or a credit limit.
BALANCE_TYPES = ("ITBD", "CLBD", "XPCD", "ITAV", "CLAV", "OPBD", "OTHR", "INFO")
# Stops a bank that never says which page is the last one.
MAX_PAGES = 500

ENDED_CONSENT = {
    "EXPIRED_SESSION",
    "CLOSED_SESSION",
    "REVOKED_SESSION",
    "SESSION_DOES_NOT_EXIST",
}


class EnableBankingClient:
    """Sends signed requests to Enable Banking. It has no access to the database."""

    def __init__(
        self,
        app_id: str,
        private_key: str,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        """Create the client.

        Args:
            app_id: The ID of the application at Enable Banking.
            private_key: Its RSA key, in the PEM format.
            transport: Sends the requests. The tests replace it.
        """
        self._app_id = app_id
        self._key = RSAKey.import_key(private_key)
        self._http = httpx2.Client(
            base_url=API_URL, timeout=TIMEOUT_SECONDS, transport=transport
        )

    def close(self) -> None:
        """Close the connections."""
        self._http.close()

    def list_banks(self, country: str) -> list[Bank]:
        """Return the banks of a country, such as GR."""
        answer = self._request("GET", "/aspsps", params={"country": country})
        return _parse(BankList, answer).aspsps

    def get_balance(self, account_id: UUID) -> int:
        """Return the current balance of an account, in cents."""
        answer = self._request("GET", f"/accounts/{account_id}/balances")
        balances = {
            balance.balance_type: balance.balance_amount.cents
            for balance in _parse(BalanceList, answer).balances
            if balance.balance_amount.currency == CURRENCY
        }
        for balance_type in BALANCE_TYPES:
            if balance_type in balances:
                return balances[balance_type]
        raise BankConnectionError("The bank gave no balance in euros.")

    def get_transactions(
        self, account_id: UUID, first_day: date, last_day: date
    ) -> list[BankTransaction]:
        """Return the booked transactions of a period in euros.

        Pending ones are left out, because they can still change or disappear.
        """
        path = f"/accounts/{account_id}/transactions"
        params = {"date_from": str(first_day), "date_to": str(last_day)}
        items: list[BankTransaction] = []
        for _ in range(MAX_PAGES):
            page = _parse(TransactionPageData, self._request("GET", path, params))
            items += [
                _to_transaction(data)
                for data in page.transactions
                if data.status == "BOOK"
                and data.transaction_amount.currency == CURRENCY
            ]
            # A page can be empty while there are more.
            if not page.continuation_key:
                return items
            params["continuation_key"] = page.continuation_key
        raise BankConnectionError("The bank gave too many pages of transactions.")

    def _request(
        self,
        method: str,
        path: str,
        params: Mapping[str, str] | None = None,
        body: Mapping[str, object] | None = None,
    ) -> httpx2.Response:
        """Send a request, and return the answer if it is a success.

        Raises:
            BankConnectionError: If there is no answer, or it is an error.
        """
        answer = self._send(method, path, params, body)
        if answer is None:
            raise BankConnectionError("Enable Banking did not answer. Try again later.")
        if not answer.is_success:
            raise _to_error(answer)
        return answer

    def _send(
        self,
        method: str,
        path: str,
        params: Mapping[str, str] | None,
        body: Mapping[str, object] | None,
    ) -> httpx2.Response | None:
        headers = {"Authorization": f"Bearer {self._make_token()}"}
        try:
            return self._http.request(
                method, path, params=params, json=body, headers=headers
            )
        except httpx2.RequestError:
            return None

    def _make_token(self) -> str:
        """Sign a token that is valid for five minutes."""
        now = int(time.time())
        header = {"typ": "JWT", "alg": "RS256", "kid": self._app_id}
        claims = {
            "iss": "enablebanking.com",
            "aud": "api.enablebanking.com",
            "iat": now,
            "exp": now + TOKEN_SECONDS,
        }
        return jwt.encode(header, claims, self._key)


def _parse[T: BankData](model: type[T], answer: httpx2.Response) -> T:
    try:
        return model.model_validate_json(answer.content)
    except ValidationError:
        # Without the cause, because it could hold the data of the bank.
        raise BankConnectionError(
            "Enable Banking gave an answer that the app doesn't understand."
        ) from None


def _get_error_code(answer: httpx2.Response) -> str:
    """Return the code of an error, such as EXPIRED_SESSION."""
    try:
        code = answer.json()["error"]
    except ValueError, KeyError, TypeError:
        code = None
    is_code = isinstance(code, str) and re.fullmatch("[A-Z_]{1,50}", code)
    return code if is_code else str(answer.status_code)


def _to_error(answer: httpx2.Response) -> BankConnectionError:
    code = _get_error_code(answer)
    if code in ENDED_CONSENT:
        return BankConsentEndedError()
    if answer.status_code == httpx2.codes.TOO_MANY_REQUESTS:
        return BankRateLimitError()
    if code == "ASPSP_PSU_ACTION_REQUIRED":
        return BankConnectionError(
            "The bank needs something from you first. Open the bank's own app."
        )
    return BankConnectionError(f"Enable Banking refused the request: {code}.")


def _to_transaction(data: TransactionData) -> BankTransaction:
    day = data.booking_date or data.value_date or data.transaction_date
    if day is None:
        raise BankConnectionError("The bank gave a transaction without a date.")
    is_out = data.credit_debit_indicator == "DBIT"
    amount = abs(data.transaction_amount.cents)
    other = data.creditor if is_out else data.debtor
    description = _clean(" ".join(data.remittance_information or []))
    if not description and data.bank_transaction_code is not None:
        description = _clean(data.bank_transaction_code.description or "")
    return BankTransaction(
        reference=data.entry_reference or None,
        booking_date=day,
        amount=-amount if is_out else amount,
        description=description,
        counterparty=_clean(other.name or "") or None if other else None,
    )


def _clean(text: str) -> str:
    """Join the spaces, and remove a character that the database can't store."""
    return " ".join(text.replace("\x00", "").split())
