"""Settings that can change without a code change."""

from dataclasses import dataclass

from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.models.mixins import PrimaryKeyMixin


class Setting(PrimaryKeyMixin, Base):
    """The saved value of one setting. Without a row, the default counts."""

    __tablename__ = "setting"

    key: Mapped[str] = mapped_column(unique=True)
    value: Mapped[int]


@dataclass(frozen=True)
class AppSettings:
    """The settings with their defaults. The field names are the keys.

    Attributes:
        income_tax_rate_bp: The income tax rate in basis points (1% is 100).
        tax_prepayment_rate_bp: The prepayment, as a part of that tax, in basis
            points.
        runway_months: How many full months the averages look back.
        month_start_day: The day of the calendar month on which a month starts.
    """

    income_tax_rate_bp: int = 2200
    tax_prepayment_rate_bp: int = 4000
    runway_months: int = 6
    month_start_day: int = 10
