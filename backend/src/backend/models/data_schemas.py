"""Responses about all of the data."""

from backend.models.schemas import Schema


class ClearedData(Schema):
    """What is left after the transactions and the accounts are deleted.

    Attributes:
        open_banks: The banks where the access of the app could not be ended. It
            ends by itself on the last day of the consent.
    """

    open_banks: list[str]
