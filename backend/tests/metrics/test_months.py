from datetime import UTC, date, datetime

import pytest

from backend.services.metrics import months
from backend.services.metrics.months import Month


@pytest.mark.parametrize(
    ("day", "start_day", "expected"),
    [
        (date(2026, 12, 10), 10, (2026, 12)),
        (date(2026, 12, 9), 10, (2026, 11)),
        (date(2027, 1, 9), 10, (2026, 12)),
        (date(2027, 1, 10), 10, (2027, 1)),
        (date(2026, 12, 31), 1, (2026, 12)),
        (date(2027, 1, 1), 1, (2027, 1)),
        (date(2026, 2, 28), 28, (2026, 2)),
        (date(2026, 2, 27), 28, (2026, 1)),
        (date(2027, 1, 27), 28, (2026, 12)),
    ],
)
def test_month_has_the_name_of_the_calendar_month_it_starts_in(
    day: date, start_day: int, expected: tuple[int, int]
) -> None:
    month = Month.containing(day, start_day)

    assert (month.year, month.number) == expected
    assert month.first_day <= day <= month.last_day


@pytest.mark.parametrize(
    ("month", "first_day", "last_day"),
    [
        (Month(2026, 12, 10), date(2026, 12, 10), date(2027, 1, 9)),
        (Month(2026, 2, 1), date(2026, 2, 1), date(2026, 2, 28)),
        (Month(2028, 2, 1), date(2028, 2, 1), date(2028, 2, 29)),
        (Month(2026, 1, 28), date(2026, 1, 28), date(2026, 2, 27)),
        (Month(2028, 2, 28), date(2028, 2, 28), date(2028, 3, 27)),
    ],
)
def test_first_and_last_day(month: Month, first_day: date, last_day: date) -> None:
    assert (month.first_day, month.last_day) == (first_day, last_day)


def test_next_and_previous_cross_the_year() -> None:
    december, january = Month(2026, 12, 10), Month(2027, 1, 10)

    assert december.next() == january
    assert january.previous() == december
    assert january.shift(-13) == Month(2025, 12, 10)
    assert december < january


def test_calendar_month_does_not_depend_on_the_start_day() -> None:
    assert Month(2026, 12, 10).calendar_month == date(2026, 12, 1)


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2026, 12, 27), date(2026, 11, 27)),
        (date(2026, 12, 31), date(2026, 11, 30)),
        (date(2027, 1, 5), date(2026, 12, 5)),
    ],
)
def test_matching_day(day: date, expected: date) -> None:
    december = Month(2026, 12, 10)

    assert december.previous().matching_day(day, december) == expected


def test_today_is_the_date_in_athens(monkeypatch: pytest.MonkeyPatch) -> None:
    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):  # type: ignore[no-untyped-def]
            return datetime(2026, 1, 9, 22, 30, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(months, "datetime", FixedDatetime)

    assert months.get_today() == date(2026, 1, 10)
