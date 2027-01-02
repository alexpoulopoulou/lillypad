"""Cash: what was taken out of the accounts and not spent yet."""

from collections.abc import Iterable

from backend.models import Transaction


def cash_left(transactions: Iterable[Transaction]) -> int:
    """Return the cash that should be left, in cents.

    Withdrawals add to it. So does every entry without an account, which is
    below zero if cash was spent. The result is below zero if more was spent
    than taken out, for example with cash from before tracking began.

    Args:
        transactions: Every transaction since tracking began.
    """
    total = 0
    for item in transactions:
        if item.account_id is None:
            total += item.amount
        elif item.is_cash:
            # What leaves the account arrives as cash, and the other way around.
            total -= item.amount
    return total
