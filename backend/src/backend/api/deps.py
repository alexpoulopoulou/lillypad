"""Dependencies of the routes."""

from typing import Annotated

from fastapi import Depends, Request
from fastgate import User, current_user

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
