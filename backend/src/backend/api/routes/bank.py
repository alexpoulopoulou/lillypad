"""Routes of the connection to the banks."""

from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import RedirectResponse

from backend.api.deps import (
    BankConnectionServiceDep,
    BankSyncServiceDep,
    NowDep,
    TodayDep,
)
from backend.api.errors import ErrorStatuses
from backend.exceptions import (
    BankConnectionError,
    BankLinkError,
    BankNotConfiguredError,
    SyncRunningError,
)
from backend.models.bank_schemas import (
    AccountSync,
    BankItem,
    BankLinkUrl,
    NewBankLink,
)

router = APIRouter(prefix="/bank", tags=["bank"])

error_statuses: ErrorStatuses = {
    BankLinkError: 400,
    BankConnectionError: 502,
    BankNotConfiguredError: 503,
    SyncRunningError: 409,
}


@router.get("/banks")
def list_banks(
    service: BankConnectionServiceDep,
    country: Annotated[str, Query(pattern="^[A-Z]{2}$")] = "GR",
) -> list[BankItem]:
    """Return the banks of a country that can be linked."""
    return service.list_banks(country)


@router.post("/link")
def start_link(
    service: BankConnectionServiceDep, new: NewBankLink, now: NowDep
) -> BankLinkUrl:
    """Start to link a bank. The user then opens the URL to sign in there."""
    return service.start(new, now)


@router.get("/callback", status_code=303, response_class=RedirectResponse)
def finish_link(
    service: BankConnectionServiceDep, now: NowDep, state: str, code: str | None = None
) -> str:
    """Finish a link. The bank sends the user here, and then the app opens."""
    service.finish(state, code, now)
    return "/"


@router.post("/sync")
def sync_banks(
    service: BankSyncServiceDep, today: TodayDep, now: NowDep
) -> list[AccountSync]:
    """Sync every linked account, and return what happened to each one."""
    return service.sync_all(today, now)
