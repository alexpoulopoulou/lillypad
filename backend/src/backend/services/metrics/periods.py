"""Periods of time that the screens show."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from backend.exceptions import ValidationError
from backend.services.metrics.months import Month


class PeriodPreset(StrEnum):
    """The periods that the user can choose without giving dates."""

    THIS_MONTH = "this_month"
    LAST_MONTH = "last_month"
    YEAR_TO_DATE = "year_to_date"


@dataclass(frozen=True)
class Period:
    """The days from the first to the last one, both included.

    Raises:
        ValidationError: If it ends before it starts.
    """

    first_day: date
    last_day: date

    def __post_init__(self) -> None:
        if self.last_day < self.first_day:
            raise ValidationError("The period ends before it starts.")

    @classmethod
    def of_month(cls, month: Month) -> Period:
        """Return the period of a whole month."""
        return cls(month.first_day, month.last_day)

    @classmethod
    def of_preset(cls, preset: PeriodPreset, today: date, start_day: int) -> Period:
        """Return the period of a preset.

        This month is the whole month, also the days after today. The year
        starts on the start day in January, so the days before it still belong
        to the last year.
        """
        month = Month.containing(today, start_day)
        match preset:
            case PeriodPreset.THIS_MONTH:
                return cls.of_month(month)
            case PeriodPreset.LAST_MONTH:
                return cls.of_month(month.previous())
            case PeriodPreset.YEAR_TO_DATE:
                return cls(Month(month.year, 1, start_day).first_day, today)

    def months(self, start_day: int) -> list[Month]:
        """Return every month that the period touches, oldest first."""
        month = Month.containing(self.first_day, start_day)
        last = Month.containing(self.last_day, start_day)
        months = [month]
        while month < last:
            month = month.next()
            months.append(month)
        return months

    def is_one_month(self, start_day: int) -> bool:
        """Tell if the period is exactly one whole month."""
        return self == Period.of_month(Month.containing(self.first_day, start_day))
