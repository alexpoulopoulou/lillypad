from datetime import date

import pytest

from backend.exceptions import ValidationError
from backend.services.metrics.months import Month
from backend.services.metrics.periods import Period, PeriodPreset


@pytest.mark.parametrize(
    ("preset", "today", "first_day", "last_day"),
    [
        ("this_month", date(2026, 12, 27), date(2026, 12, 10), date(2027, 1, 9)),
        ("this_month", date(2027, 1, 5), date(2026, 12, 10), date(2027, 1, 9)),
        ("last_month", date(2027, 1, 10), date(2026, 12, 10), date(2027, 1, 9)),
        ("last_month", date(2026, 1, 20), date(2025, 12, 10), date(2026, 1, 9)),
        ("year_to_date", date(2026, 3, 1), date(2026, 1, 10), date(2026, 3, 1)),
        # Before the start day in January, it is still the last year.
        ("year_to_date", date(2027, 1, 9), date(2026, 1, 10), date(2027, 1, 9)),
        ("year_to_date", date(2027, 1, 10), date(2027, 1, 10), date(2027, 1, 10)),
    ],
)
def test_presets(preset: str, today: date, first_day: date, last_day: date) -> None:
    period = Period.of_preset(PeriodPreset(preset), today, start_day=10)

    assert period == Period(first_day, last_day)


def test_months_that_a_period_touches() -> None:
    period = Period(date(2026, 11, 9), date(2027, 1, 10))

    assert period.months(start_day=10) == [
        Month(2026, 10, 10),
        Month(2026, 11, 10),
        Month(2026, 12, 10),
        Month(2027, 1, 10),
    ]
    assert Period.of_month(Month(2026, 12, 10)).months(10) == [Month(2026, 12, 10)]


@pytest.mark.parametrize(
    ("first_day", "last_day", "expected"),
    [
        (date(2026, 12, 10), date(2027, 1, 9), True),
        (date(2026, 12, 10), date(2027, 1, 8), False),
        (date(2026, 12, 11), date(2027, 1, 9), False),
        (date(2026, 12, 10), date(2027, 2, 9), False),
        (date(2026, 12, 1), date(2026, 12, 31), False),
    ],
)
def test_is_one_month(first_day: date, last_day: date, expected: bool) -> None:
    assert Period(first_day, last_day).is_one_month(start_day=10) is expected


def test_period_that_ends_before_it_starts_is_refused() -> None:
    with pytest.raises(ValidationError, match="ends before it starts"):
        Period(date(2026, 1, 2), date(2026, 1, 1))
