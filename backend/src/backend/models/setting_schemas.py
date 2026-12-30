"""Requests and responses about the settings."""

from pydantic import ConfigDict

from backend.models.schemas import Schema
from backend.models.setting import AppSettings


class SettingValues(Schema):
    """Every setting. A change needs all of them, so none is reset by mistake.

    Attributes:
        income_tax_rate_bp: The income tax rate in basis points (1% is 100).
        tax_prepayment_rate_bp: The prepayment, as a part of that tax, in basis
            points.
        runway_months: How many full months the averages look back.
        month_start_day: The day of the calendar month on which a month starts.
    """

    model_config = ConfigDict(extra="forbid")

    income_tax_rate_bp: int
    tax_prepayment_rate_bp: int
    runway_months: int
    month_start_day: int

    def to_settings(self) -> AppSettings:
        """Return the values in the form that the service works with."""
        return AppSettings(**self.model_dump())
