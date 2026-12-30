from datetime import date

from factories import make_expense_category, make_transaction

from backend.services.metrics.months import Month
from backend.services.metrics.usual import UsualSpending, usual_spending

FOOD = make_expense_category("Food")
FUN = make_expense_category("Fun")
DECEMBER = Month(2026, 12, 10)


def test_average_over_the_full_months_before() -> None:
    transactions = [
        # Further back than 3 months.
        make_transaction(-900_00, FOOD, date(2026, 9, 9)),
        make_transaction(-100_00, FOOD, date(2026, 9, 10)),
        make_transaction(-50_00, FOOD, date(2026, 10, 15)),
        make_transaction(-30_00, FUN, date(2026, 11, 10)),
        make_transaction(-60_00, FOOD, date(2026, 12, 9)),
        # The month itself.
        make_transaction(-900_00, FOOD, date(2026, 12, 10)),
    ]

    usual = usual_spending(transactions, DECEMBER, 3)

    # A month without spending in a category counts as zero.
    assert usual == UsualSpending(3, {FOOD.id: 70_00, FUN.id: 10_00})


def test_running_month_counts_the_same_days_only() -> None:
    transactions = [
        make_transaction(-10_00, FOOD, date(2026, 10, 10)),
        make_transaction(-20_00, FOOD, date(2026, 10, 27)),
        make_transaction(-40_00, FOOD, date(2026, 10, 28)),
        make_transaction(-80_00, FOOD, date(2026, 11, 5)),
        make_transaction(-50_00, FOOD, date(2026, 11, 27)),
        make_transaction(-99_00, FOOD, date(2026, 12, 9)),
    ]

    on_27_december = usual_spending(transactions, DECEMBER, 6, date(2026, 12, 27))
    on_5_january = usual_spending(transactions, DECEMBER, 6, date(2027, 1, 5))

    assert on_27_december == UsualSpending(2, {FOOD.id: 40_00})
    assert on_5_january == UsualSpending(2, {FOOD.id: 100_00})


def test_short_history_uses_the_months_there_are() -> None:
    transactions = [make_transaction(-30_00, FOOD, date(2026, 11, 20))]

    assert usual_spending(transactions, DECEMBER, 6) == UsualSpending(
        1, {FOOD.id: 30_00}
    )


def test_no_history() -> None:
    transactions = [make_transaction(-30_00, FOOD, date(2026, 12, 20))]

    assert usual_spending(transactions, DECEMBER, 6) == UsualSpending(0, {})
    assert usual_spending([], DECEMBER, 6) == UsualSpending(0, {})


def test_average_is_rounded_to_the_nearest_cent() -> None:
    transactions = [
        make_transaction(-1, FOOD, date(2026, 10, 10)),
        make_transaction(-1, FOOD, date(2026, 11, 10)),
        make_transaction(-1, FUN, date(2026, 11, 10)),
        make_transaction(0, FUN, date(2026, 9, 10)),
    ]

    assert usual_spending(transactions, DECEMBER, 3).by_category == {
        FOOD.id: 1,
        FUN.id: 0,
    }
