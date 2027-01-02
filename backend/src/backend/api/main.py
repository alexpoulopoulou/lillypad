"""Collects the routes of the API."""

from fastapi import APIRouter, Depends
from fastgate import Provider, create_router

from backend.api import deps
from backend.api.errors import ErrorResponse, ErrorStatuses
from backend.api.routes import (
    accounts,
    balances,
    bank,
    categories,
    category_groups,
    data,
    docs,
    health,
    insights,
    overview,
    rules,
    settings,
    sheets,
    transactions,
    user,
)

API_PREFIX = "/api/v1"

# The mapping of each module that has one.
error_mappings: list[ErrorStatuses] = [
    deps.error_statuses,
    transactions.error_statuses,
    categories.error_statuses,
    category_groups.error_statuses,
    rules.error_statuses,
    bank.error_statuses,
    accounts.error_statuses,
]


def create_api_router(sign_in: Provider) -> APIRouter:
    """Create the router that every route goes under.

    New routes go in the private router, so nobody has to remember to protect
    them. The health check and sign-in are the only public routes.

    Args:
        sign_in: The provider that signs users in.
    """
    router = APIRouter(
        prefix=API_PREFIX,
        responses={"default": {"model": ErrorResponse, "description": "Error"}},
    )
    router.include_router(health.router)
    router.include_router(create_router(sign_in), prefix="/auth", tags=["auth"])

    router.include_router(create_private_router())
    return router


def create_private_router() -> APIRouter:
    """Create the router for everything that only the allowed account can use."""
    router = APIRouter(
        dependencies=[
            Depends(deps.get_allowed_user),
            Depends(deps.require_same_origin),
        ]
    )
    router.include_router(docs.router)
    router.include_router(overview.router)
    router.include_router(insights.router)
    router.include_router(balances.router)
    router.include_router(transactions.router)
    router.include_router(categories.router)
    router.include_router(category_groups.router)
    router.include_router(rules.router)
    router.include_router(settings.router)
    router.include_router(bank.router)
    router.include_router(accounts.router)
    router.include_router(user.router)
    router.include_router(data.router)
    router.include_router(sheets.router)
    return router
