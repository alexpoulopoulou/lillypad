"""Health check route."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def check_health() -> dict[str, str]:
    """Report that the app is up."""
    return {"status": "ok"}
