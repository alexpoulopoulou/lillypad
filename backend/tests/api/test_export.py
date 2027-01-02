"""The Excel file with the transactions."""

from datetime import date, datetime
from io import BytesIO
from typing import Any

import pytest
from factories import (
    make_account,
    make_bank_transaction,
    make_expense_category,
    make_transaction,
    save,
)
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from backend.models import CategoryGroup, Scope

URL = "/api/v1/transactions/export"


def export(user: TestClient, **params: str) -> list[dict[str, Any]]:
    """Return the rows of the file. A cell without a value is left out."""
    response = user.get(URL, params=params)
    assert response.status_code == 200, response.text
    assert "attachment" in response.headers["content-disposition"]
    sheet = load_workbook(BytesIO(response.content)).active
    assert sheet is not None
    names, *rows = sheet.iter_rows(values_only=True)
    return [
        {
            str(name): value
            for name, value in zip(names, row, strict=True)
            if value is not None
        }
        for row in rows
    ]


def test_has_every_detail(user: TestClient, session: Session) -> None:
    account = make_account("Everyday")
    food = make_expense_category("Food")
    food.group = CategoryGroup(name="Home")
    item = make_bank_transaction(account, -1_234_50, food)
    item.description, item.counterparty, item.note = "Card", "Shop", "For two"
    save(session, account, item)

    assert export(user) == [
        {
            "Date": datetime(2026, 1, 15),
            "Counterparty": "Shop",
            "Description": "Card",
            "Amount (EUR)": -1234.5,
            "Kind": "Expense",
            "Group": "Home",
            "Category": "Food",
            "Scope": "Private",
            "Account": "Everyday",
            "Note": "For two",
        }
    ]


def test_filters_by_day_and_scope(user: TestClient, session: Session) -> None:
    for amount, day, scope in [
        (-1_00, date(2026, 1, 1), Scope.BUSINESS),
        (-4_00, date(2026, 2, 28), Scope.BUSINESS),
        (-2_00, date(2026, 2, 1), Scope.BUSINESS),
        (-3_00, date(2026, 2, 2), Scope.PRIVATE),
        (-5_00, date(2026, 3, 1), Scope.BUSINESS),
    ]:
        save(session, make_transaction(amount, day=day, scope=scope))

    period = {"from": "2026-02-01", "to": "2026-02-28"}
    rows = export(user, **period, scope="business")
    assert [row["Amount (EUR)"] for row in rows] == [-2, -4]
    assert len(export(user)) == 5
    assert export(user, **{"from": "2027-01-01"}) == []


def test_tells_the_kinds_apart(user: TestClient, session: Session) -> None:
    save(
        session,
        make_transaction(5_00, day=date(2026, 1, 1)),
        make_transaction(-5_00, day=date(2026, 1, 2), is_transfer=True),
        make_transaction(-5_00, day=date(2026, 1, 3), is_tax_payment=True),
    )
    kinds = [row["Kind"] for row in export(user)]
    assert kinds == ["Income", "Transfer", "Tax payment"]


@pytest.mark.parametrize("text", ["=1+1", "https://example.com", "a\x0bb"])
def test_a_text_stays_a_text(user: TestClient, session: Session, text: str) -> None:
    item = make_transaction(-1_00)
    item.description = text
    save(session, item)

    response = user.get(URL)
    sheet = load_workbook(BytesIO(response.content)).active
    assert sheet is not None
    cell = sheet["C2"]
    assert (cell.data_type, cell.hyperlink) == ("s", None)


def test_refuses_a_reversed_period(user: TestClient) -> None:
    params = {"from": "2026-02-01", "to": "2026-01-01"}
    assert user.get(URL, params=params).status_code == 422
