from datetime import date

from factories import make_expense_category, make_transaction

from backend.models import CategoryType, Transaction
from backend.services.metrics.changes import Change, find_changes
from backend.services.metrics.months import Month

RENT = make_expense_category("Rent", type=CategoryType.FIXED)
FOOD = make_expense_category("Food")
FUN = make_expense_category("Fun")
DECEMBER = Month(2026, 12, 10)
RUNNING, FINISHED = date(2026, 12, 20), date(2027, 1, 10)


def names(changes: list[Change]) -> list[str]:
    return [change.name for change in changes]


def test_finished_month_is_compared_with_whole_months() -> None:
    transactions = [
        make_transaction(-500_00, RENT, date(2026, 11, 30)),
        make_transaction(-100_00, FOOD, date(2026, 11, 30)),
        make_transaction(-40_00, FUN, date(2026, 11, 30)),
        make_transaction(-400_00, RENT, date(2027, 1, 9)),
        make_transaction(-130_00, FOOD, date(2027, 1, 9)),
        make_transaction(-40_00, FUN, date(2026, 12, 10)),
        make_transaction(-999_00, day=date(2026, 12, 10)),
    ]

    changes = find_changes(transactions, DECEMBER, FINISHED, 6).changes

    # No change in "Fun", and uncategorised expenses are not listed.
    assert changes == [
        Change(RENT.id, "Rent", 400_00, 500_00),
        Change(FOOD.id, "Food", 130_00, 100_00),
    ]
    assert [change.difference for change in changes] == [-100_00, 30_00]


def test_bill_on_a_different_day_is_not_a_change() -> None:
    late_before = make_transaction(-500_00, RENT, date(2026, 12, 5))
    early_before = make_transaction(-500_00, RENT, date(2026, 11, 10))
    paid_now = make_transaction(-500_00, RENT, date(2026, 12, 11))

    # Paid earlier than usual, and not paid yet.
    assert find_changes([late_before, paid_now], DECEMBER, RUNNING, 6).changes == []
    assert find_changes([early_before], DECEMBER, RUNNING, 6).changes == []


def test_higher_bill_is_a_change_while_the_month_is_running() -> None:
    transactions = [
        make_transaction(-500_00, RENT, date(2026, 12, 5)),
        make_transaction(-520_00, RENT, date(2026, 12, 11)),
    ]

    assert find_changes(transactions, DECEMBER, RUNNING, 6).changes == [
        Change(RENT.id, "Rent", 520_00, 500_00)
    ]


def test_missing_bill_is_a_change_after_the_month() -> None:
    transactions = [make_transaction(-500_00, RENT, date(2026, 11, 10))]

    assert find_changes(transactions, DECEMBER, FINISHED, 6).changes == [
        Change(RENT.id, "Rent", 0, 500_00)
    ]


def test_variable_category_is_compared_with_the_same_days() -> None:
    transactions = [
        make_transaction(-30_00, FOOD, date(2026, 11, 20)),
        make_transaction(-70_00, FOOD, date(2026, 11, 21)),
        make_transaction(-45_00, FOOD, date(2026, 12, 20)),
        # Added by hand for later.
        make_transaction(-99_00, FOOD, date(2026, 12, 21)),
    ]

    assert find_changes(transactions, DECEMBER, RUNNING, 6).changes == [
        Change(FOOD.id, "Food", 45_00, 30_00)
    ]


def test_only_the_five_largest_are_listed() -> None:
    transactions: list[Transaction] = []
    for euros in range(1, 8):
        category = make_expense_category(f"Category {euros}")
        amount = euros * 100 * (1 if euros % 2 else -1)
        transactions += [
            make_transaction(-50_00, category, date(2026, 11, 10)),
            make_transaction(-50_00 + amount, category, date(2026, 12, 10)),
        ]

    changes = find_changes(transactions, DECEMBER, FINISHED, 6).changes

    assert names(changes) == [f"Category {euros}" for euros in (7, 6, 5, 4, 3)]


def test_without_history_nothing_is_a_change() -> None:
    transactions = [make_transaction(-50_00, FOOD, date(2026, 12, 10))]

    assert find_changes(transactions, DECEMBER, RUNNING, 6).changes == []
    assert find_changes([], DECEMBER, RUNNING, 6).changes == []


def test_new_category_is_a_change() -> None:
    transactions = [
        make_transaction(-50_00, FOOD, date(2026, 11, 10)),
        make_transaction(-50_00, FOOD, date(2026, 12, 10)),
        make_transaction(-20_00, FUN, date(2026, 12, 10)),
    ]

    changes = find_changes(transactions, DECEMBER, FINISHED, 6).changes

    assert changes == [Change(FUN.id, "Fun", 20_00, 0)]


def test_counts_the_months_it_compares_with() -> None:
    transactions = [make_transaction(-30_00, FOOD, date(2026, 10, 10))]

    assert find_changes(transactions, DECEMBER, RUNNING, 6).month_count == 2
    assert find_changes(transactions, DECEMBER, RUNNING, 1).month_count == 1
    assert find_changes([], DECEMBER, RUNNING, 6).month_count == 0
