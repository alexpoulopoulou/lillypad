from datetime import date

import pytest
from factories import (
    make_bank_transaction,
    make_expense_category,
    make_income_category,
    make_snapshot,
    make_transaction,
    save,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import Account, Scope

URL = "/api/v1/balances"


@pytest.fixture
def accounts(session: Session) -> list[Account]:
    """Save three accounts. The last one has no balance. Today is 20 March 2026."""
    one = Account(name="One", bank="Test Bank", scope=Scope.PRIVATE)
    two = Account(name="Two", bank="Test Bank", scope=Scope.BUSINESS)
    unsynced = Account(name="Unsynced", bank="Test Bank", scope=Scope.PRIVATE)
    save(session, two, unsynced, one)
    save(
        session,
        make_snapshot(one.id, date(2026, 2, 9), 100_00),
        make_snapshot(one.id, date(2026, 3, 9), 200_00),
        make_snapshot(one.id, date(2026, 3, 19), 300_00),
        make_snapshot(two.id, date(2026, 3, 12), 100_00),
    )
    return [one, two, unsynced]


def test_total_is_the_sum_of_the_accounts(
    user: TestClient, accounts: list[Account]
) -> None:
    body = user.get(URL).json()

    cards = body["accounts"]
    assert [card["account_id"] for card in cards] == [str(item.id) for item in accounts]
    assert [(card["balance"], card["share"]) for card in cards] == [
        (300_00, 0.75),
        (100_00, 0.25),
        (None, None),
    ]
    assert body["total"] == sum(card["balance"] or 0 for card in cards) == 400_00
    assert (cards[1]["name"], cards[1]["bank"]) == ("Two", "Test Bank")
    assert cards[1]["scope"] == "business"


def test_no_accounts(user: TestClient) -> None:
    body = user.get(URL).json()

    assert (body["total"], body["accounts"]) == (0, [])


@pytest.mark.usefixtures("accounts")
def test_history(user: TestClient) -> None:
    history = user.get(URL).json()["history"]

    numbers = [point["month"]["number"] for point in history]
    assert numbers == [*range(4, 13), 1, 2, 3]
    assert [point["amount"] for point in history] == [
        *[None] * 9,
        {"total": 100_00, "business": 0, "private": 100_00},
        {"total": 200_00, "business": 0, "private": 200_00},
        {"total": 400_00, "business": 100_00, "private": 300_00},
    ]


@pytest.mark.usefixtures("accounts")
def test_change_this_month(user: TestClient) -> None:
    cards = user.get(URL).json()["accounts"]

    # The second account has no balance from before the month.
    assert [card["change"] for card in cards] == [100_00, None, None]


@pytest.mark.usefixtures("accounts")
def test_tax_split_adds_up_to_the_total(user: TestClient, session: Session) -> None:
    salary = make_income_category()
    save(
        session,
        make_transaction(1_000_00, salary, date(2026, 1, 10)),
        make_transaction(-100_00, day=date(2026, 2, 10), is_tax_payment=True),
        # Added by hand for later.
        make_transaction(1_000_00, salary, date(2026, 3, 21)),
    )

    body = user.get(URL).json()

    # 30.8% of the salary, minus the payment.
    assert body["tax"] == {"set_aside": 208_00, "vat": 0, "yours_to_use": 192_00}
    assert sum(body["tax"].values()) == body["total"]


def test_last_payments(
    user: TestClient, session: Session, accounts: list[Account]
) -> None:
    one, two, _ = accounts
    food, salary = make_expense_category(), make_income_category()
    withdrawal = make_bank_transaction(one, -50_00, day=date(2026, 3, 19))
    withdrawal.is_transfer = True
    tax = make_bank_transaction(one, -60_00, day=date(2026, 3, 19))
    tax.is_tax_payment = True
    save(
        session,
        make_bank_transaction(one, -3_00, food, date(2026, 3, 11)),
        make_bank_transaction(one, -1_00, food, date(2026, 3, 10)),
        make_bank_transaction(one, -2_00, day=date(2026, 3, 12)),
        make_bank_transaction(two, -4_00, food, date(2026, 2, 1)),
        # None of these is a payment.
        withdrawal,
        tax,
        make_bank_transaction(one, 5_00, food, date(2026, 3, 19)),
        make_bank_transaction(one, 900_00, salary, date(2026, 3, 19)),
        # Cash is in no account.
        make_transaction(-7_00, food, date(2026, 3, 19)),
    )

    cards = user.get(URL).json()["accounts"]

    assert [[item["amount"] for item in card["last_payments"]] for card in cards] == [
        [-2_00, -3_00],
        [-4_00],
        [],
    ]
    assert cards[0]["last_payments"][0]["booking_date"] == "2026-03-12"
