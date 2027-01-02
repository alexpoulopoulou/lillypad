"""Reads bank accounts through Enable Banking: https://enablebanking.com/docs/api/.

The requests carry a token, and the answers hold financial data. None of it may
get into a log or an error message.
"""

import re
import time
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from functools import cached_property
from uuid import UUID

import httpx2
from joserfc import jwt
from joserfc.jwk import RSAKey
from pydantic import ValidationError

from backend.core.config import JobSettings
from backend.exceptions import (
    BankConnectionError,
    BankConsentEndedError,
    BankRateLimitError,
)
from backend.models.bank_data import (
    AuthorizationData,
    BalanceList,
    Bank,
    BankData,
    BankList,
    BankTransaction,
    ConsentData,
    TransactionData,
    TransactionPageData,
)
from backend.services.withdrawals import is_cash_withdrawal

API_URL = "https://api.enablebanking.com"
TOKEN_SECONDS = 300
TIMEOUT_SECONDS = 30
MAX_ATTEMPTS = 4
FIRST_DELAY_SECONDS = 1.0
# A user waits for the answer, so a longer wait counts as a failure.
MAX_DELAY_SECONDS = 30.0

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
        redirect_uri: str,
        transport: httpx2.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """Create the client.

        Args:
            app_id: The ID of the application at Enable Banking.
            private_key: Its RSA key, in the PEM format.
            redirect_uri: Where a bank sends the user back to.
            transport: Sends the requests. The tests replace it.
            sleep: Waits this many seconds. The tests replace it.
        """
        self._app_id = app_id
        self._redirect_uri = redirect_uri
        self._sleep = sleep
        self._private_key = private_key
        self._http = httpx2.Client(
            base_url=API_URL, timeout=TIMEOUT_SECONDS, transport=transport
        )

    @cached_property
    def _key(self) -> RSAKey:
        # Reading a key is slow, so it waits until the first request.
        return RSAKey.import_key(self._private_key)

    def close(self) -> None:
        """Close the connections."""
        self._http.close()

    def list_banks(self, country: str) -> list[Bank]:
        """Return the banks of a country, such as GR."""
        answer = self._request("GET", "/aspsps", params={"country": country})
        return _parse(BankList, answer).aspsps

    def start_authorization(
        self,
        bank: str,
        country: str,
        customer_type: str,
        state: str,
        valid_until: datetime,
    ) -> str:
        """Ask for the consent of the user, and return the URL to give it."""
        body = {
            "access": {
                "valid_until": valid_until.isoformat(),
                "balances": True,
                "transactions": True,
            },
            "aspsp": {"name": bank, "country": country},
            "psu_type": customer_type,
            "state": state,
            "redirect_url": self._redirect_uri,
        }
        return _parse(AuthorizationData, self._request("POST", "/auth", body=body)).url

    def finish_authorization(self, code: str) -> ConsentData:
        """Exchange the code of the bank for the consent. A code works once."""
        return _parse(
            ConsentData, self._request("POST", "/sessions", body={"code": code})
        )

    def close_session(self, session_id: str) -> None:
        """End the access to a bank that the user gave.

        Raises:
            BankConnectionError: If Enable Banking doesn't answer, or refuses.
        """
        self._request("DELETE", f"/sessions/{session_id}")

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

        A problem that can pass is tried again, with a longer wait each time.

        Raises:
            BankConnectionError: If there is no answer, or it is an error.
        """
        delay = FIRST_DELAY_SECONDS
        for attempt in range(1, MAX_ATTEMPTS + 1):
            answer = self._send(method, path, params, body)
            wait = _get_wait(method, answer, delay)
            if wait is None or attempt == MAX_ATTEMPTS:
                break
            self._sleep(wait)
            delay *= 2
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


def create_bank_client(
    settings: JobSettings, transport: httpx2.BaseTransport | None = None
) -> EnableBankingClient | None:
    """Create the client, or return `None` if Enable Banking is not set up."""
    if (
        settings.enable_banking_app_id is None
        or settings.enable_banking_private_key is None
        or settings.enable_banking_redirect_uri is None
    ):
        return None
    return EnableBankingClient(
        settings.enable_banking_app_id,
        settings.enable_banking_private_key.get_secret_value(),
        settings.enable_banking_redirect_uri,
        transport,
    )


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
    description = clean_text(" ".join(data.remittance_information or []))
    if not description and data.bank_transaction_code is not None:
        description = clean_text(data.bank_transaction_code.description or "")
    return BankTransaction(
        reference=data.entry_reference or None,
        booking_date=day,
        amount=-amount if is_out else amount,
        description=description,
        counterparty=clean_text(other.name or "") or None if other else None,
        is_withdrawal=is_cash_withdrawal(data, description),
    )


def clean_text(text: str) -> str:
    """Join the spaces, and remove a character that the database can't store."""
    return " ".join(text.replace("\x00", "").split())


def _get_wait(
    method: str, answer: httpx2.Response | None, delay: float
) -> float | None:
    """Return how long to wait before the next attempt, or `None` for no attempt."""
    # The first attempt may have worked, and only a read can safely run twice.
    is_read = method == "GET"
    if answer is None:
        return delay if is_read else None
    is_limited = answer.status_code == httpx2.codes.TOO_MANY_REQUESTS
    is_broken = answer.is_server_error or (
        answer.status_code == httpx2.codes.REQUEST_TIMEOUT
    )
    if not is_limited and not (is_broken and is_read):
        return None
    wanted = _get_retry_after(answer)
    if wanted is None:
        # The limit of a bank is for the whole day, so a short wait can't help.
        is_daily = _get_error_code(answer) == "ASPSP_RATE_LIMIT_EXCEEDED"
        return None if is_daily else delay
    return wanted if wanted <= MAX_DELAY_SECONDS else None


def _get_retry_after(answer: httpx2.Response) -> float | None:
    """Read the header, which holds seconds or a date."""
    value = answer.headers.get("Retry-After", "")
    if value.isdecimal():
        return float(value)
    try:
        moment = parsedate_to_datetime(value)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return max(0.0, (moment - datetime.now(UTC)).total_seconds())
