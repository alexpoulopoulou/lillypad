"""Routes of the user."""

from fastapi import APIRouter

from backend.api.deps import AllowedUserDep
from backend.models.user_schemas import SignedInUser

router = APIRouter(prefix="/user", tags=["user"])


@router.get("")
def get_user(user: AllowedUserDep) -> SignedInUser:
    """Return the account that is signed in."""
    return SignedInUser.model_validate(user)
