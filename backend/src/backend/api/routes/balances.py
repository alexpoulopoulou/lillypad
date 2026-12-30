"""Route of the Balances screen."""

from fastapi import APIRouter

from backend.api.deps import BalanceServiceDep, TodayDep
from backend.models.balances import BalancesOverview

router = APIRouter(prefix="/balances", tags=["balances"])


@router.get("")
def get_balances(service: BalanceServiceDep, today: TodayDep) -> BalancesOverview:
    """Return the total balance, every account and the last 12 months."""
    return service.get(today)
