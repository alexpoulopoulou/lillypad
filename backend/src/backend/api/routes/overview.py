"""Route of the Overview screen."""

from fastapi import APIRouter

from backend.api.deps import OverviewServiceDep, PeriodDep
from backend.models.overview import Overview

router = APIRouter(prefix="/overview", tags=["overview"])


@router.get("")
def get_overview(service: OverviewServiceDep, period: PeriodDep) -> Overview:
    """Return the savings and the expenses of a period."""
    return service.get(period)
