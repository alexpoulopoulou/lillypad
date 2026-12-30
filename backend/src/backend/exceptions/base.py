"""Base errors, which the errors of each service extend."""


class ServiceError(Exception):
    """Signal that a service could not do what was asked.

    The user sees the message, so it must not hold internal details.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(ServiceError):
    """Signal that something does not exist."""

    def __init__(self, resource: str) -> None:
        super().__init__(f"{resource} not found.")


class ValidationError(ServiceError):
    """Signal that a value breaks a rule."""


class ConflictError(ServiceError):
    """Signal that a change conflicts with what is already there."""
