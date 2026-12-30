"""Dependencies of the routes."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastgate import User, current_user
from sqlalchemy.orm import Session

from backend.api.errors import ErrorStatuses
from backend.core.config import Settings
from backend.exceptions import AccountNotAllowedError

error_statuses: ErrorStatuses = {AccountNotAllowedError: 403}


def get_settings(request: Request) -> Settings:
    """Return the configuration of the app."""
    settings = request.app.state.settings
    assert isinstance(settings, Settings)
    return settings


SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_session(request: Request) -> Iterator[Session]:
    """Give a database session, and close it after the request.

    It never commits by itself, because only services commit. Closing it undoes
    everything that is not committed.
    """
    with Session(request.app.state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def get_allowed_user(
    user: Annotated[User, Depends(current_user)], settings: SettingsDep
) -> User:
    """Return the signed-in user, if it is the one who can use the app.

    fastgate lets every Google account sign in, so this check decides access.

    Raises:
        AccountNotAllowedError: If it is another account, or Google did not
            verify the email address.
    """
    is_allowed = (
        user.email_verified is True
        and user.email is not None
        and user.email.casefold() == settings.allowed_email.casefold()
    )
    if not is_allowed:
        raise AccountNotAllowedError
    return user


AllowedUserDep = Annotated[User, Depends(get_allowed_user)]


def require_same_origin(request: Request) -> None:
    """Refuse a change that a page of another site sent.

    The session cookie is `SameSite=Lax`, so a browser still sends it with a
    form on another subdomain. A browser sets this header itself, and a page
    can't change it. A client that is not a browser doesn't send it.

    Raises:
        HTTPException: With the status 403 if the request came from another site.
    """
    is_change = request.method not in ("GET", "HEAD", "OPTIONS")
    site = request.headers.get("Sec-Fetch-Site", "same-origin")
    if is_change and site not in ("same-origin", "none"):
        raise HTTPException(403, "The request came from another site.")
