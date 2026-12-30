"""Route of the Insights screen."""

from fastapi import APIRouter

from backend.api.deps import InsightsServiceDep, PeriodDep, TodayDep
from backend.models.insights import Insights

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("")
def get_insights(
    service: InsightsServiceDep, period: PeriodDep, today: TodayDep
) -> Insights:
    """Return the charts and figures of Insights for a period."""
    return service.get(period, today)
