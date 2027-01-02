"""Writes the transactions to an Excel file, which Google Sheets can read."""

from collections.abc import Mapping, Sequence
from io import BytesIO
from uuid import UUID

import xlsxwriter

from backend.models import Transaction
from backend.models.transaction_schemas import ExportFilter
from backend.repositories.account import AccountRepository
from backend.repositories.transaction import TransactionRepository

# The name and the width of each column.
COLUMNS = {
    "Date": 12,
    "Counterparty": 28,
    "Description": 44,
    "Amount (EUR)": 14,
    "Kind": 13,
    "Group": 18,
    "Category": 22,
    "Scope": 10,
    "Account": 22,
    "VAT included": 14,
    "VAT paid": 12,
    "Note": 30,
}


class ExportService:
    """Writes the transactions to an Excel file."""

    def __init__(
        self, transactions: TransactionRepository, accounts: AccountRepository
    ) -> None:
        self.transactions = transactions
        self.accounts = accounts

    def export(self, filters: ExportFilter) -> bytes:
        """Return an Excel file with the matching transactions, oldest first."""
        accounts = {account.id: account.name for account in self.accounts.list_all()}
        return _write(self.transactions.list_matches(filters), accounts)


def _write(items: Sequence[Transaction], accounts: Mapping[UUID, str]) -> bytes:
    output = BytesIO()
    with xlsxwriter.Workbook(output, {"in_memory": True}) as book:
        header = book.add_format({"bold": True})
        day = book.add_format({"num_format": "yyyy-mm-dd"})
        money = book.add_format({"num_format": "#,##0.00"})
        sheet = book.add_worksheet("Transactions")
        for column, (name, width) in enumerate(COLUMNS.items()):
            sheet.set_column(column, column, width)
            sheet.write_string(0, column, name, header)
        sheet.freeze_panes(1, 0)
        sheet.autofilter(0, 0, len(items), len(COLUMNS) - 1)

        for row, item in enumerate(items, start=1):
            category = item.category
            group = category.group if category else None
            texts = {
                "Counterparty": item.counterparty,
                "Description": item.description,
                "Kind": _get_kind(item),
                "Group": group.name if group else None,
                "Category": category.name if category else None,
                "Scope": item.scope.value.capitalize(),
                "Account": accounts[item.account_id] if item.account_id else None,
                "Note": item.note,
            }
            amounts = {
                "Amount (EUR)": item.amount,
                "VAT included": item.vat.amount if item.vat else None,
                "VAT paid": item.vat.paid_amount if item.vat else None,
            }
            for column, name in enumerate(COLUMNS):
                if name == "Date":
                    sheet.write_datetime(row, column, item.booking_date, day)
                elif (amount := amounts.get(name)) is not None:
                    sheet.write_number(row, column, amount / 100, money)
                elif text := texts.get(name):
                    # Always as text, so nothing from a bank runs as a formula.
                    sheet.write_string(row, column, text)
    return output.getvalue()


def _get_kind(item: Transaction) -> str:
    if item.is_transfer:
        return "Transfer"
    if item.is_tax_payment:
        return "Tax payment"
    if item.covered_vat:
        return "VAT payment"
    return "Income" if item.amount > 0 else "Expense"
