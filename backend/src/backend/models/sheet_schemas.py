"""Requests and responses about saving to Google Sheets."""

from backend.models.schemas import Schema


class SheetStart(Schema):
    """Where the user lets the app save a file in their Google Drive."""

    url: str
