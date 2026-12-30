"""Parts that several responses share. Every amount is in cents."""

from datetime import date

from pydantic import BaseModel, ConfigDict


class Schema(BaseModel):
    """Base of the responses. It can read the results of the metrics."""

    model_config = ConfigDict(from_attributes=True)


class AmountByScope(Schema):
    """An amount, and its business and private parts."""

    total: int
    business: int
    private: int


class PeriodInfo(Schema):
    """The period of a response. If it is one month, the titles say "monthly"."""

    first_day: date
    last_day: date
    is_one_month: bool


class MonthInfo(Schema):
    """A month, named after the calendar month it starts in."""

    year: int
    number: int
    first_day: date
    last_day: date
