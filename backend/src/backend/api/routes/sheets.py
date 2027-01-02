"""Routes that save the transactions as a Google Sheet."""

import logging

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from backend.api.deps import AllowedUserDep, NowDep, SheetServiceDep, TodayDep
from backend.exceptions.sheet import SheetError
from backend.models.sheet_schemas import SheetStart
from backend.models.transaction_schemas import ExportFilter
from backend.services.sheet import PendingSheet

router = APIRouter(prefix="/sheets", tags=["sheets"])

logger = logging.getLogger(__name__)

ACCOUNT_PAGE = "/settings/account"
"""The page of the frontend that starts this, and shows what went wrong."""

SESSION_KEY = "sheet"


@router.post("/start")
def start_sheet(
    request: Request,
    service: SheetServiceDep,
    filters: ExportFilter,
    user: AllowedUserDep,
    now: NowDep,
) -> SheetStart:
    """Start to save transactions. The user then opens the URL to give access."""
    url, pending = service.start(filters, user.email or "", now)
    request.session[SESSION_KEY] = pending.model_dump(mode="json")
    return SheetStart(url=url)


@router.get("/callback", status_code=303, response_class=RedirectResponse)
def finish_sheet(
    request: Request,
    service: SheetServiceDep,
    now: NowDep,
    today: TodayDep,
    state: str,
    code: str | None = None,
) -> str:
    """Save the transactions. Google sends the user here, and then the sheet opens.

    The frontend gets a code of our own if it failed.
    """
    saved = request.session.pop(SESSION_KEY, None)
    pending = None if saved is None else PendingSheet.model_validate(saved)
    try:
        return service.finish(pending, state, code, now, today)
    except SheetError as error:
        logger.warning("No Google Sheet was saved: %s", error.message)
        return f"{ACCOUNT_PAGE}?error={error.reason}"
