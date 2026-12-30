"""Compares the text of transactions with the patterns of rules."""

import unicodedata

from backend.models import RuleField, Transaction


def simplify(text: str) -> str:
    """Return a text without case, accents and extra spaces.

    So "Καφές", "ΚΑΦΕΣ" and "καφες" are all the same.
    """
    letters = unicodedata.normalize("NFD", text.casefold())
    without_accents = "".join(
        letter for letter in letters if not unicodedata.combining(letter)
    )
    return " ".join(without_accents.split())


def is_match(pattern: str, field: RuleField, item: Transaction) -> bool:
    """Tell if a field of a transaction contains the pattern."""
    texts: dict[RuleField, list[str | None]] = {
        RuleField.DESCRIPTION: [item.description],
        RuleField.COUNTERPARTY: [item.counterparty],
        RuleField.ANY: [item.description, item.counterparty],
    }
    wanted = simplify(pattern)
    return any(wanted in simplify(text) for text in texts[field] if text)
