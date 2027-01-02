"""What is in the Google Sheet with the transactions."""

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
from fake_google import FakeGoogle
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet
from sqlalchemy.orm import Session

from backend.models import CategoryGroup, Scope


def read_sheet(user: TestClient, google: FakeGoogle, **filters: str) -> Worksheet:
    """Save a sheet, and return what Google got."""
    start = user.post("/api/v1/sheets/start", json=filters)
    assert start.status_code == 200, start.text
    end = user.get(google.approve(start.json()["url"]))
    assert end.headers["location"].startswith("https://docs.google.com/"), end.text
    # An Excel file is a ZIP file, which starts with these letters.
    content = google.uploads[-1]
    sheet = load_workbook(BytesIO(content[content.index(b"PK") :])).active
    assert isinstance(sheet, Worksheet)
    return sheet


def export(
    user: TestClient, google: FakeGoogle, **filters: str
) -> list[dict[str, Any]]:
    """Return the rows of the sheet. A cell without a value is left out."""
    names, *rows = read_sheet(user, google, **filters).iter_rows(values_only=True)
    return [
        {
            str(name): value
            for name, value in zip(names, row, strict=True)
            if value is not None
        }
        for row in rows
    ]


def test_has_every_detail(
    user: TestClient, google: FakeGoogle, session: Session
) -> None:
    account = make_account("Everyday")
    food = make_expense_category("Food")
    food.group = CategoryGroup(name="Home")
    item = make_bank_transaction(account, -1_234_50, food)
    item.description, item.counterparty, item.note = "Card", "Shop", "For two"
    save(session, account, item)

    assert export(user, google) == [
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


def test_filters_by_day_and_scope(
    user: TestClient, google: FakeGoogle, session: Session
) -> None:
    for amount, day, scope in [
        (-1_00, date(2026, 1, 1), Scope.BUSINESS),
        (-4_00, date(2026, 2, 28), Scope.BUSINESS),
        (-2_00, date(2026, 2, 1), Scope.BUSINESS),
        (-3_00, date(2026, 2, 2), Scope.PRIVATE),
        (-5_00, date(2026, 3, 1), Scope.BUSINESS),
    ]:
        save(session, make_transaction(amount, day=day, scope=scope))

    period = {"from": "2026-02-01", "to": "2026-02-28"}
    rows = export(user, google, **period, scope="business")
    assert [row["Amount (EUR)"] for row in rows] == [-2, -4]
    assert len(export(user, google)) == 5
    assert export(user, google, **{"from": "2027-01-01"}) == []


def test_tells_the_kinds_apart(
    user: TestClient, google: FakeGoogle, session: Session
) -> None:
    save(
        session,
        make_transaction(5_00, day=date(2026, 1, 1)),
        make_transaction(-5_00, day=date(2026, 1, 2), is_transfer=True),
        make_transaction(-5_00, day=date(2026, 1, 3), is_tax_payment=True),
    )
    kinds = [row["Kind"] for row in export(user, google)]
    assert kinds == ["Income", "Transfer", "Tax payment"]


@pytest.mark.parametrize("text", ["=1+1", "https://example.com", "a\x0bb"])
def test_a_text_stays_a_text(
    user: TestClient, google: FakeGoogle, session: Session, text: str
) -> None:
    item = make_transaction(-1_00)
    item.description = text
    save(session, item)

    cell = read_sheet(user, google)["C2"]
    assert (cell.data_type, cell.hyperlink) == ("s", None)


def test_refuses_a_reversed_period(user: TestClient) -> None:
    filters = {"from": "2026-02-01", "to": "2026-01-01"}
    assert user.post("/api/v1/sheets/start", json=filters).status_code == 422
