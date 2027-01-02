"""Routes that work on all of the data."""

from fastapi import APIRouter

from backend.api.deps import DataServiceDep, NowDep
from backend.models.data_schemas import ClearedData

router = APIRouter(prefix="/data", tags=["data"])


@router.delete("")
def clear_data(service: DataServiceDep, now: NowDep) -> ClearedData:
    """Delete every transaction and account, and end the access to the banks.

    The categories, budgets, rules and settings stay.
    """
    return service.clear(now)
