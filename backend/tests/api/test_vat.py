"""The VAT of freelance invoices, from the income to the payment."""

from datetime import date
from typing import Any

import pytest
from factories import (
    make_account,
    make_bank_transaction,
    make_expense_category,
    make_income_category,
    make_transaction,
    save,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.models import Category, IncomeSource, Transaction

URL = "/api/v1/transactions"
IN_JANUARY, IN_FEBRUARY = date(2026, 1, 15), date(2026, 2, 15)


@pytest.fixture
def freelance() -> Category:
    return make_income_category("Projects", IncomeSource.FREELANCE)


@pytest.fixture
def invoice(session: Session, freelance: Category) -> Transaction:
    account = make_account()
    save(session, account)
    item = make_bank_transaction(account, 1_240_00, freelance, IN_JANUARY)
    save(session, item)
    return item


@pytest.fixture
def payment(session: Session) -> Transaction:
    account = make_account("Two")
    save(session, account)
    item = make_bank_transaction(account, -149_99, day=IN_FEBRUARY)
    save(session, item)
    return item


def change(user: TestClient, item: Transaction, **values: Any) -> dict[str, Any]:
    response = user.patch(f"{URL}/{item.id}", json=values)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def refuse(user: TestClient, item: Transaction, **values: Any) -> str:
    response = user.patch(f"{URL}/{item.id}", json=values)
    assert response.status_code == 422
    return str(response.json()["detail"])


def vat_category(user: TestClient) -> dict[str, Any]:
    [found] = [item for item in user.get("/api/v1/categories").json() if item["is_vat"]]
    return dict(found)


def pay(user: TestClient, item: Transaction, *invoices: Transaction) -> dict[str, Any]:
    return change(
        user,
        item,
        category_id=vat_category(user)["id"],
        pays_vat_of=[str(invoice.id) for invoice in invoices],
    )


def find(user: TestClient, item: Transaction) -> dict[str, Any]:
    items = user.get(URL).json()["items"]
    return next(dict(other) for other in items if other["id"] == str(item.id))


def overview(user: TestClient, day: date) -> dict[str, Any]:
    first = day.replace(day=10).isoformat()
    last = day.replace(month=day.month + 1, day=9).isoformat()
    body: dict[str, Any] = user.get(
        "/api/v1/overview", params={"from": first, "to": last}
    ).json()
    return body


def vat_row(overview: dict[str, Any]) -> dict[str, Any]:
    rows = overview["budget"]["categories"]
    return next(dict(row) for row in rows if row["name"] == "VAT")


def test_vat_is_planned_and_only_the_payment_is_spent(
    user: TestClient, invoice: Transaction, payment: Transaction
) -> None:
    body = change(user, invoice, vat_amount=240_00)
    assert body["vat"] == {"amount": 240_00, "payment_id": None, "paid_amount": None}

    january = overview(user, IN_JANUARY)
    assert january["expenses"]["total"] == 0
    row = vat_row(january)
    assert (row["group"], row["planned"], row["actual"]) == ("Business", 240_00, 0)
    assert row["has_spending"]
    assert january["budget"]["total"]["planned"] == 240_00
    # 30.8% of the income without its VAT.
    assert january["savings"]["total"] == 1_240_00 - 308_00

    assert pay(user, payment, invoice)["pays_vat_of"] == [str(invoice.id)]

    january = overview(user, IN_JANUARY)
    assert january["expenses"] == {"total": 149_99, "business": 149_99, "private": 0}
    row = vat_row(january)
    assert (row["planned"], row["actual"]) == (240_00, 149_99)
    february = overview(user, IN_FEBRUARY)
    assert february["expenses"]["total"] == 0
    assert (vat_row(february)["planned"], vat_row(february)["actual"]) == (0, 0)
    assert find(user, invoice)["vat"] == {
        "amount": 240_00,
        "payment_id": str(payment.id),
        "paid_amount": 149_99,
    }


def test_cash_flow_has_the_real_payment(
    user: TestClient, invoice: Transaction, payment: Transaction
) -> None:
    change(user, invoice, vat_amount=240_00)
    pay(user, payment, invoice)

    flow = user.get("/api/v1/insights").json()["cash_flow"]

    assert [month["expenses"] for month in flow[:2]] == [0, 149_99]


def test_unpaid_vat_is_set_aside(
    user: TestClient, invoice: Transaction, payment: Transaction
) -> None:
    change(user, invoice, vat_amount=240_00)
    tax = user.get("/api/v1/balances").json()["tax"]
    assert tax == {"set_aside": 308_00, "vat": 240_00, "yours_to_use": -548_00}

    pay(user, payment, invoice)

    body = user.get("/api/v1/balances").json()
    assert body["tax"]["vat"] == 0
    # It left the account, so the card shows it.
    payments = [card["last_payments"] for card in body["accounts"]]
    assert [[item["amount"] for item in items] for items in payments] == [
        [],
        [-149_99],
    ]


def test_a_payment_is_split_by_the_vat_of_its_invoices(
    user: TestClient, session: Session, freelance: Category, payment: Transaction
) -> None:
    invoices = [
        make_transaction(1_000_00, freelance, IN_JANUARY),
        make_transaction(1_000_00, freelance, IN_JANUARY),
        make_transaction(1_000_00, freelance, IN_JANUARY),
    ]
    save(session, *invoices)
    for item, amount in zip(invoices, (100_00, 100_00, 100_01), strict=True):
        change(user, item, vat_amount=amount)

    pay(user, payment, *invoices)
    paid = [find(user, item)["vat"]["paid_amount"] for item in invoices]
    assert sum(paid) == 149_99
    assert max(paid) - min(paid) <= 1

    # Without its VAT, an invoice leaves its part to the others.
    change(user, invoices[0], vat_amount=None)
    paid = [find(user, item)["vat"]["paid_amount"] for item in invoices[1:]]
    assert sum(paid) == 149_99

    user.patch(f"{URL}/{payment.id}", json={"pays_vat_of": [str(invoices[1].id)]})
    assert find(user, invoices[1])["vat"]["paid_amount"] == 149_99
    assert find(user, invoices[2])["vat"]["paid_amount"] is None


def test_lists_what_is_not_paid(
    user: TestClient, session: Session, freelance: Category, payment: Transaction
) -> None:
    old, new = (
        make_transaction(1_000_00, freelance, day) for day in (IN_JANUARY, IN_FEBRUARY)
    )
    save(session, old, new, make_transaction(1_000_00, freelance))
    change(user, old, vat_amount=100_00)
    change(user, new, vat_amount=100_00)

    def ids(**params: str) -> list[str]:
        body = user.get(f"{URL}/unpaid-vat", params=params).json()
        return [item["id"] for item in body]

    assert ids() == [str(new.id), str(old.id)]
    pay(user, payment, old)
    assert ids() == [str(new.id)]
    assert ids(payment_id=str(payment.id)) == [str(new.id), str(old.id)]


@pytest.mark.parametrize(
    "values",
    [{"category_id": None}, {"is_transfer": True}, {"is_tax_payment": True}],
)
def test_vat_is_unpaid_again_when_the_payment_is_something_else(
    user: TestClient,
    invoice: Transaction,
    payment: Transaction,
    values: dict[str, Any],
) -> None:
    change(user, invoice, vat_amount=240_00)
    pay(user, payment, invoice)

    assert change(user, payment, **values)["pays_vat_of"] == []

    assert find(user, invoice)["vat"]["paid_amount"] is None


@pytest.mark.parametrize(
    "values",
    [
        {"category_id": None},
        {"is_transfer": True},
        {"is_tax_payment": True},
        {"vat_amount": None},
    ],
)
def test_vat_goes_when_it_is_no_freelance_income(
    user: TestClient, invoice: Transaction, values: dict[str, Any]
) -> None:
    change(user, invoice, vat_amount=240_00)

    assert change(user, invoice, **values)["vat"] is None


def test_other_changes_keep_the_vat(
    user: TestClient, invoice: Transaction, payment: Transaction
) -> None:
    change(user, invoice, vat_amount=240_00)
    pay(user, payment, invoice)

    assert change(user, invoice, note="Hi")["vat"]["paid_amount"] == 149_99
    assert change(user, payment, note="Hi")["pays_vat_of"] == [str(invoice.id)]


@pytest.mark.parametrize("amount", [0, -1, 1_240_00])
def test_vat_is_a_part_of_the_income(
    user: TestClient, invoice: Transaction, amount: int
) -> None:
    assert "part of the amount" in refuse(user, invoice, vat_amount=amount)


def test_only_freelance_income_has_vat(
    user: TestClient, session: Session, payment: Transaction
) -> None:
    salary = make_transaction(1_000_00, make_income_category())
    save(session, salary)

    assert "freelance" in refuse(user, salary, vat_amount=1_00)
    assert "freelance" in refuse(user, payment, vat_amount=1_00)


def test_refuses_a_wrong_payment(
    user: TestClient, session: Session, invoice: Transaction, payment: Transaction
) -> None:
    other = make_transaction(-10_00)
    save(session, other)
    assert "for VAT" in refuse(user, other, pays_vat_of=[str(invoice.id)])

    change(user, invoice, vat_amount=240_00)
    vat = vat_category(user)["id"]
    missing = [str(payment.id)]
    assert "no VAT" in refuse(user, other, category_id=vat, pays_vat_of=missing)

    pay(user, payment, invoice)
    again = [str(invoice.id)]
    assert "already paid" in refuse(user, other, category_id=vat, pays_vat_of=again)


def test_manual_entries(user: TestClient, freelance: Category) -> None:
    """Their amount can change, and they can be deleted."""

    def add(**values: Any) -> dict[str, Any]:
        new = {"booking_date": "2026-01-15", "scope": "private"} | values
        response = user.post(URL, json=new)
        assert response.status_code == 201, response.text
        return dict(response.json())

    def get_vat() -> Any:
        return user.get(f"{URL}/unpaid-vat").json()

    user.post(
        "/api/v1/categories",
        json={"name": "Jobs", "type": "income", "income_source": "freelance"},
    )
    [jobs] = [c for c in user.get("/api/v1/categories").json() if c["name"] == "Jobs"]
    income = add(amount=124_00, category_id=jobs["id"], vat_amount=24_00)
    paid = add(
        amount=-20_00,
        category_id=vat_category(user)["id"],
        pays_vat_of=[income["id"]],
    )
    assert get_vat() == []

    user.patch(f"{URL}/{paid['id']}", json={"amount": -15_00})
    items = user.get(URL).json()["items"]
    assert [item["vat"]["paid_amount"] for item in items if item["vat"]] == [15_00]

    assert user.delete(f"{URL}/{paid['id']}").status_code == 204
    assert [item["id"] for item in get_vat()] == [income["id"]]
    assert user.delete(f"{URL}/{income['id']}").status_code == 204
    assert get_vat() == []


def test_the_category_lists_the_invoices_too(
    user: TestClient, invoice: Transaction, payment: Transaction
) -> None:
    change(user, invoice, vat_amount=240_00)
    pay(user, payment, invoice)

    page = user.get(URL, params={"category_id": vat_category(user)["id"]}).json()

    assert [item["id"] for item in page["items"]] == [str(payment.id), str(invoice.id)]


def test_uses_a_category_that_has_the_name(
    user: TestClient, session: Session, invoice: Transaction
) -> None:
    mine = make_expense_category("Vat")
    save(session, mine)

    change(user, invoice, vat_amount=240_00)

    assert vat_category(user)["id"] == str(mine.id)


def test_an_income_can_not_be_the_category(
    user: TestClient, session: Session, invoice: Transaction
) -> None:
    save(session, make_income_category("VAT"))

    assert "Rename" in refuse(user, invoice, vat_amount=240_00)


def test_protects_the_category(user: TestClient, invoice: Transaction) -> None:
    change(user, invoice, vat_amount=240_00)
    url = f"/api/v1/categories/{vat_category(user)['id']}"

    assert user.delete(url).status_code == 409
    income = {"name": "VAT", "type": "income", "income_source": "other"}
    assert user.put(url, json=income).status_code == 422

    change(user, invoice, vat_amount=None)
    assert user.delete(url).status_code == 204


def test_has_no_rules(
    user: TestClient, invoice: Transaction, payment: Transaction
) -> None:
    """A rule doesn't know the invoices, so the VAT would count twice."""
    change(user, invoice, vat_amount=240_00)
    pay(user, payment, invoice)
    vat = vat_category(user)["id"]

    rule = {"field": "any", "pattern": "Tax office", "category_id": vat}
    assert user.post("/api/v1/rules", json=rule).status_code == 422
    body = {"transaction_id": str(payment.id)}
    assert user.post("/api/v1/rules/remember", json=body).status_code == 422


def test_planned_vat_of_each_month(
    user: TestClient, session: Session, freelance: Category, payment: Transaction
) -> None:
    url = "/api/v1/categories/planned-vat"
    assert user.get(url).json() == []
    # Months start on the 10th, so the last one still belongs to January.
    days = [date(2026, 2, 10), IN_JANUARY, date(2026, 2, 9)]
    invoices = [make_transaction(1_000_00, freelance, day) for day in days]
    save(session, *invoices)
    for item, amount in zip(invoices, (1_00, 20_00, 300_00), strict=True):
        change(user, item, vat_amount=amount)
    # It stays planned after it is paid.
    pay(user, payment, invoices[1])

    vat = vat_category(user)["id"]
    assert user.get(url).json() == [
        {"category_id": vat, "month": "2026-01-01", "amount": 320_00},
        {"category_id": vat, "month": "2026-02-01", "amount": 1_00},
    ]

    change(user, invoices[0], is_transfer=True)
    assert len(user.get(url).json()) == 1
