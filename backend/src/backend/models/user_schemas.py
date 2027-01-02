"""Responses about the user."""

from backend.models.schemas import Schema


class SignedInUser(Schema):
    """The account that is signed in."""

    email: str
