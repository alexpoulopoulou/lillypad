"""The response of the Overview screen."""

from backend.models.schemas import AmountByScope, PeriodInfo, Schema


class Overview(Schema):
    """What the Overview shows for a period.

    Attributes:
        savings: Income − tax provision − expenses.
        savings_before_tax: Income − expenses.
        expenses: The spending, without tax payments.
    """

    period: PeriodInfo
    savings: AmountByScope
    savings_before_tax: AmountByScope
    expenses: AmountByScope
