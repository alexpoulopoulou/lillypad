"""Collects the routes of the API."""

from fastapi import APIRouter

from backend.api.errors import ErrorResponse, ErrorStatuses
from backend.api.routes import health

API_PREFIX = "/api/v1"

api_router = APIRouter(
    prefix=API_PREFIX,
    responses={"default": {"model": ErrorResponse, "description": "Error"}},
)
api_router.include_router(health.router)

# The mapping of each route module that has one.
error_mappings: list[ErrorStatuses] = []
