"""Collects the routes of the API."""

from fastapi import APIRouter
from fastgate import Provider, create_router

from backend.api import deps
from backend.api.errors import ErrorResponse, ErrorStatuses
from backend.api.routes import health

API_PREFIX = "/api/v1"

# The mapping of each module that has one.
error_mappings: list[ErrorStatuses] = [deps.error_statuses]


def create_api_router(sign_in: Provider) -> APIRouter:
    """Create the router that every route goes under.

    Args:
        sign_in: The provider that signs users in.
    """
    router = APIRouter(
        prefix=API_PREFIX,
        responses={"default": {"model": ErrorResponse, "description": "Error"}},
    )
    router.include_router(health.router)
    router.include_router(create_router(sign_in), prefix="/auth", tags=["auth"])
    return router
