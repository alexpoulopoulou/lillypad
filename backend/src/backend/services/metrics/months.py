"""Months that start on a day the user chooses."""

from calendar import monthrange
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Self
from zoneinfo import ZoneInfo

TIME_ZONE = ZoneInfo("Europe/Athens")


def get_today() -> date:
    """Return the date of today in Athens."""
    return datetime.now(TIME_ZONE).date()


@dataclass(frozen=True, order=True)
class Month:
    """A month from the start day to the day before the next one.

    It has the name of the calendar month it starts in: with start day 10,
    December is 10 December to 9 January.

    Attributes:
        year: The year of the calendar month it starts in.
        number: The number of that calendar month, from 1 to 12.
        start_day: The day it starts on, from 1 to 28.
    """

    year: int
    number: int
    start_day: int = field(compare=False)

    @classmethod
    def containing(cls, day: date, start_day: int) -> Self:
        """Return the month that a day belongs to."""
        month = cls(day.year, day.month, start_day)
        return month if day.day >= start_day else month.previous()

    @property
    def first_day(self) -> date:
        """The day the month starts."""
        return date(self.year, self.number, self.start_day)

    @property
    def last_day(self) -> date:
        """The day before the next month starts."""
        return self.next().first_day - timedelta(days=1)

    @property
    def calendar_month(self) -> date:
        """The first day of the calendar month that gives this month its name."""
        return date(self.year, self.number, 1)

    def next(self) -> Self:
        """Return the month after this one."""
        return self.shift(1)

    def previous(self) -> Self:
        """Return the month before this one."""
        return self.shift(-1)

    def shift(self, months: int) -> Self:
        """Return the month that is this many months later, or earlier if negative."""
        year, index = divmod(self.year * 12 + self.number - 1 + months, 12)
        return type(self)(year, index + 1, self.start_day)

    def matching_day(self, day: date, month: Self) -> date:
        """Return the day of this month that matches a day of another month.

        The 27th matches the 27th. In a calendar month without that day, the
        last day of the calendar month matches.

        Args:
            day: A day of the other month.
            month: The other month.
        """
        is_after_new_calendar_month = day.month != month.number
        start = self.next() if is_after_new_calendar_month else self
        length = monthrange(start.year, start.number)[1]
        return date(start.year, start.number, min(day.day, length))
