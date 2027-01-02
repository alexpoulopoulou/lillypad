"""Saves the transactions as a Google Sheet."""

import secrets
from datetime import date, datetime, timedelta

from pydantic import AwareDatetime, BaseModel

from backend.exceptions.sheet import SheetError, SheetReason
from backend.models.transaction_schemas import ExportFilter
from backend.services.export import ExportService
from backend.services.google_drive import GoogleDriveClient

# How long the user has to give access.
START_TIME = timedelta(minutes=10)


class PendingSheet(BaseModel):
    """What to save once the user comes back from Google.

    It lives in the signed session of the user, and only once.
    """

    state: str
    verifier: str
    expires_at: AwareDatetime
    filters: dict[str, str]


class SheetService:
    """Saves the transactions as a Google Sheet."""

    def __init__(self, export: ExportService, client: GoogleDriveClient) -> None:
        self.export = export
        self.client = client

    def start(
        self, filters: ExportFilter, email: str, now: datetime
    ) -> tuple[str, PendingSheet]:
        """Return the page where the user gives access, and what to remember."""
        pending = PendingSheet(
            state=secrets.token_urlsafe(32),
            verifier=secrets.token_urlsafe(48),
            expires_at=now + START_TIME,
            filters=filters.model_dump(mode="json", by_alias=True, exclude_none=True),
        )
        url = self.client.make_authorization_url(pending.state, pending.verifier, email)
        return url, pending

    def finish(
        self,
        pending: PendingSheet | None,
        state: str,
        code: str | None,
        now: datetime,
        today: date,
    ) -> str:
        """Save the transactions, and return the address of the sheet.

        Args:
            pending: What `start` gave. `None` if it is used or lost.
            state: The state that Google sent back.
            code: The code to get access with. `None` if the user refused.
            now: The current time.
            today: The date of today, for the title.

        Raises:
            SheetError: If nothing was saved.
        """
        if (
            pending is None
            or not secrets.compare_digest(pending.state.encode(), state.encode())
            or pending.expires_at <= now
        ):
            raise SheetError(SheetReason.EXPIRED, "The start is not valid any more.")
        if code is None:
            raise SheetError(SheetReason.REFUSED, "The user gave no access.")
        token = self.client.get_token(code, pending.verifier)
        filters = ExportFilter.model_validate(pending.filters)
        title = _make_title(filters, today)
        return self.client.save_sheet(token, title, self.export.export(filters))


def _make_title(filters: ExportFilter, today: date) -> str:
    parts = [f"Lillypad transactions, saved {today}"]
    if filters.first_day is not None:
        parts.append(f"from {filters.first_day}")
    if filters.last_day is not None:
        parts.append(f"until {filters.last_day}")
    if filters.scope is not None:
        parts.append(filters.scope.value)
    return ", ".join(parts)
