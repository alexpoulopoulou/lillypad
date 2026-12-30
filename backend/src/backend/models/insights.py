"""The response of the Insights screen."""

from uuid import UUID

from backend.models.schemas import MonthInfo, Schema


class CashFlowMonth(Schema):
    """The money that came in and went out in one month, with tax payments."""

    month: MonthInfo
    income: int
    expenses: int
    net: int


class WealthMonth(Schema):
    """The net cash flow since tracking began, up to the end of a month."""

    month: MonthInfo
    total: int


class RunwayInfo(Schema):
    """How many months the total balance would last without income.

    Attributes:
        months: `None` without a balance, a full month or expenses.
        month_count: How many full months the average expenses are over.
    """

    months: float | None
    month_count: int


class CategorySpending(Schema):
    """The spending of one category."""

    category_id: UUID
    name: str
    amount: int


class SpendingOfType(Schema):
    """The spending of one type, with its two largest categories."""

    total: int
    largest: list[CategorySpending]


class SpendingSplit(Schema):
    """The spending of the period by type. The parts add up to the expenses."""

    fixed: SpendingOfType
    variable: SpendingOfType
    uncategorised: SpendingOfType


class Insights(Schema):
    """What Insights shows for a period.

    Attributes:
        cash_flow: The 12 months of the year in which the period ends.
        wealth: Every month since tracking began, whatever the period is.
        runway: Based on today's balance, whatever the period is.
    """

    cash_flow: list[CashFlowMonth]
    wealth: list[WealthMonth]
    runway: RunwayInfo
    spending: SpendingSplit
