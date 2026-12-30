"""Routes of the accounts. The Balances screen lists them."""

from uuid import UUID

from fastapi import APIRouter

from backend.api.deps import AccountServiceDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import AccountNotFoundError
from backend.models.account_schemas import AccountInput, AccountItem

router = APIRouter(prefix="/accounts", tags=["accounts"])

error_statuses: ErrorStatuses = {AccountNotFoundError: 404}


@router.put("/{account_id}")
def change_account(
    service: AccountServiceDep, account_id: UUID, account: AccountInput
) -> AccountItem:
    """Change the name and the scope of an account."""
    return service.change(account_id, account)
