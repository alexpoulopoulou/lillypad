"""Serves the built frontend, so it is one site with the API."""

from http import HTTPStatus

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

START_PAGE = "index.html"
HASHED_FILES = "assets/"
"""The folder of the files that have a hash of their content in the name."""


class FrontendFiles(StaticFiles):
    """The files of the frontend, and its start page for every screen.

    The files are public, like the sign-in page. They hold no personal data: the
    frontend gets that from the API.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        """Return a file, or the start page if the path is one of a screen.

        Raises:
            HTTPException: If the path is not a page of the frontend.
        """
        # The API has its own routes, so an address that gets here is unknown.
        if path == "api" or path.startswith("api/"):
            raise HTTPException(HTTPStatus.NOT_FOUND)
        if path == ".":
            path = START_PAGE
        try:
            response = await super().get_response(path, scope)
        except HTTPException as error:
            is_file = "." in path.rsplit("/", 1)[-1]
            if error.status_code != HTTPStatus.NOT_FOUND or is_file:
                raise
            # The frontend reads the address and shows the right screen.
            path = START_PAGE
            response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = _get_cache_rule(path)
        return response


def _get_cache_rule(path: str) -> str:
    if path == START_PAGE:
        # It names the other files, and an old one would name files that are gone.
        return "no-store"
    if path.startswith(HASHED_FILES):
        return "public, max-age=31536000, immutable"
    return "no-cache"
