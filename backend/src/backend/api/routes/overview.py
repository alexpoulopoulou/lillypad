"""Route of the Overview screen."""

from fastapi import APIRouter

from backend.api.deps import OverviewServiceDep, PeriodDep, TodayDep
from backend.models.overview import Overview

router = APIRouter(prefix="/overview", tags=["overview"])


@router.get("")
def get_overview(
    service: OverviewServiceDep, period: PeriodDep, today: TodayDep
) -> Overview:
    """Return the savings, the expenses and the budget of a period, and the charts."""
    return service.get(period, today)
