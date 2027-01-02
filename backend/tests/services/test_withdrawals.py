from typing import Any

import pytest

from backend.models.bank_data import TransactionData
from backend.services.withdrawals import is_cash_withdrawal


def check(description: str = "Card 12", **values: Any) -> bool:
    data = {
        "transaction_amount": {"currency": "EUR", "amount": "50"},
        "credit_debit_indicator": "DBIT",
        "status": "BOOK",
    }
    return is_cash_withdrawal(
        TransactionData.model_validate(data | values), description
    )


@pytest.mark.parametrize(
    "code",
    [
        {"code": "CustomerCardTransactions", "sub_code": "CashWithdrawal"},
        {"code": "PMNT-CCRD", "sub_code": "CWDL"},
        {"code": "ATM", "sub_code": None},
    ],
)
def test_bank_gives_the_kind(code: dict[str, str | None]) -> None:
    assert check(bank_transaction_code=code)
    # Money that comes in is no withdrawal.
    assert not check(bank_transaction_code=code, credit_debit_indicator="CRDT")
    assert not check("Withdrawal fee", bank_transaction_code=code)


def test_card_company_gives_the_kind_of_shop() -> None:
    assert check(merchant_category_code="6011")
    assert not check(merchant_category_code="5511")


@pytest.mark.parametrize(
    ("description", "is_found"),
    [
        ("Cash withdrawal at Main Street", True),
        ("ATM WITHDRAWAL 123", True),
        ("ΑΝΆΛΗΨΗ ATM 123", True),
        ("Cash withdrawal fee", False),
        ("ΠΡΟΜΗΘΕΙΑ ΑΝΑΛΗΨΗΣ", False),
        ("ΕΞΟΔΑ ΑΝΑΛΗΨΗ", False),
        ("Batman tickets", False),
        ("", False),
    ],
)
def test_only_the_text_says_it(description: str, is_found: bool) -> None:
    assert check(description) is is_found


def test_other_payments() -> None:
    assert not check(
        bank_transaction_code={
            "code": "MerchantCardTransactions",
            "sub_code": "Point-of-Sale(POS)Payment",
        }
    )
