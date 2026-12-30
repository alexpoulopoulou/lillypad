"""Turns every error into the same JSON format."""

from collections.abc import Iterable, Mapping
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from backend.exceptions import ServiceError

# The browser itself opens these, so a person sees what they answer.
SIGN_IN_PATHS = {"/api/v1/auth/login", "/api/v1/auth/callback"}

type ErrorStatuses = Mapping[type[ServiceError], int]
"""The HTTP status code of each service error. Every route module has its own."""


class FieldError(BaseModel):
    """What is wrong with one field of a request."""

    field: str
    message: str


class ErrorResponse(BaseModel):
    """The body of every error response."""

    detail: str
    errors: list[FieldError] = []


def register_error_handlers(app: FastAPI, mappings: Iterable[ErrorStatuses]) -> None:
    """Make the app answer every error with an `ErrorResponse`.

    A service error that is in no mapping is a mistake in the code, so it gets
    the same answer as an unexpected error.

    Args:
        app: The app to change.
        mappings: The mappings of the route modules.
    """
    statuses = {error: code for mapping in mappings for error, code in mapping.items()}

    def handle_service_error(_: Request, error: Exception) -> JSONResponse:
        assert isinstance(error, ServiceError)
        code = next(statuses[kind] for kind in type(error).__mro__ if kind in statuses)
        return _respond(code, error.message)

    for error in statuses:
        app.add_exception_handler(error, handle_service_error)
    app.add_exception_handler(HTTPException, _handle_http_error)
    app.add_exception_handler(RequestValidationError, _handle_request_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)


def _handle_http_error(request: Request, error: Exception) -> Response:
    assert isinstance(error, HTTPException)
    detail: object = error.detail
    if request.url.path in SIGN_IN_PATHS:
        return _return_to_sign_in(error.status_code, detail)
    if isinstance(detail, dict):
        # The errors of fastgate are an object with this text.
        detail = detail.get("error_description")
    if not isinstance(detail, str):
        detail = HTTPStatus(error.status_code).phrase
    return _respond(error.status_code, detail, headers=error.headers)


def _return_to_sign_in(status_code: int, detail: object) -> RedirectResponse:
    """Open the sign-in page of the frontend, with a code of our own.

    fastgate logs the details. The visitor can choose them in the callback URL,
    so none of them get into the new one.
    """
    if isinstance(detail, dict) and detail.get("error") == "access_denied":
        code = "cancelled"
    else:
        code = "unavailable" if status_code >= 500 else "failed"
    return RedirectResponse(f"/login?error={code}", status_code=303)


def _handle_request_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    # The refused input stays out of the answer, because it can be sensitive.
    errors = [
        FieldError(
            field=".".join(str(part) for part in problem["loc"]),
            message=problem["msg"],
        )
        for problem in error.errors()
    ]
    return _respond(422, "The request is not valid.", errors)


def _handle_unexpected_error(_: Request, error: Exception) -> JSONResponse:
    # Starlette raises the error again after this answer, so the server logs it.
    return _respond(500, HTTPStatus.INTERNAL_SERVER_ERROR.phrase)


def _respond(
    status_code: int,
    detail: str,
    errors: list[FieldError] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(detail=detail, errors=errors or [])
    return JSONResponse(body.model_dump(), status_code=status_code, headers=headers)
