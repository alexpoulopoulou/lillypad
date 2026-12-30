"""Routes of the connection to the banks."""

from typing import Annotated

from fastapi import APIRouter, Query

from backend.api.deps import BankConnectionServiceDep, NowDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import BankConnectionError, BankNotConfiguredError
from backend.models.bank_schemas import BankItem, BankLinkUrl, NewBankLink

router = APIRouter(prefix="/bank", tags=["bank"])

error_statuses: ErrorStatuses = {
    BankConnectionError: 502,
    BankNotConfiguredError: 503,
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
