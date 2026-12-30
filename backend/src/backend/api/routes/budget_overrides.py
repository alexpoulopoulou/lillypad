"""Routes of the budgets that differ in one month."""

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path

from backend.api.deps import BudgetOverrideServiceDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import BudgetOverrideNotFoundError
from backend.models.budget_override_schemas import (
    BudgetOverrideInput,
    BudgetOverrideItem,
)

router = APIRouter(prefix="/budget-overrides", tags=["budget overrides"])

error_statuses: ErrorStatuses = {BudgetOverrideNotFoundError: 404}


def get_calendar_month(
    year: Annotated[int, Path(ge=2000, le=2099)],
    month: Annotated[int, Path(ge=1, le=12)],
) -> date:
    """Read a month from the path, as the first day of the calendar month."""
    return date(year, month, 1)


CalendarMonthDep = Annotated[date, Depends(get_calendar_month)]


@router.get("")
def list_budget_overrides(
    service: BudgetOverrideServiceDep,
) -> list[BudgetOverrideItem]:
    """Return every override, oldest month first."""
    return service.list_all()


@router.put("/{category_id}/{year}/{month}")
def set_budget_override(
    service: BudgetOverrideServiceDep,
    category_id: UUID,
    calendar_month: CalendarMonthDep,
    override: BudgetOverrideInput,
) -> BudgetOverrideItem:
    """Set the budget of a category in one month."""
    return service.set(category_id, calendar_month, override.amount)


@router.delete("/{category_id}/{year}/{month}", status_code=204)
def remove_budget_override(
    service: BudgetOverrideServiceDep,
    category_id: UUID,
    calendar_month: CalendarMonthDep,
) -> None:
    """Remove an override, so the usual budget counts again."""
    service.remove(category_id, calendar_month)
