"""Recognises the withdrawals of cash."""

from backend.models.bank_data import TransactionData
from backend.services.matching import simplify

# Each bank names the kind of a transaction in its own way. CWDL is ISO 20022.
CODES = {"atm", "cashwithdrawal", "cwdl"}
# The kind of shop, as card companies number them: a cash desk, and an ATM.
SHOP_CODES = {"6010", "6011"}
# For banks that only say it in the text.
PHRASES = ("cash withdrawal", "atm withdrawal", "αναληψη")
# The fee of a withdrawal is an expense, and can have the same code or text.
FEE_WORDS = {"fee", "fees", "charge", "commission", "προμηθεια", "εξοδα"}


def is_cash_withdrawal(data: TransactionData, description: str) -> bool:
    """Tell if the money of a transaction was taken out as cash."""
    words = simplify(description).split()
    if data.credit_debit_indicator != "DBIT" or not FEE_WORDS.isdisjoint(words):
        return False
    kind = data.bank_transaction_code
    codes = {
        "".join(filter(str.isalpha, code)).casefold()
        for code in ((kind.code, kind.sub_code) if kind else ())
        if code
    }
    # With spaces around it, a phrase only matches whole words.
    text = f" {' '.join(words)} "
    return (
        not CODES.isdisjoint(codes)
        or data.merchant_category_code in SHOP_CODES
        or any(f" {phrase} " in text for phrase in PHRASES)
    )
