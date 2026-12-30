"""Compares the text of transactions with the patterns of rules."""

import unicodedata

from backend.models import RuleField, Transaction

# A shorter pattern would match too many other transactions.
MIN_LETTERS = 3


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


def suggest_pattern(text: str) -> str | None:
    """Return the part of a text that similar transactions probably share.

    It is the longest part without numbers, because those are often different
    each time, such as a date or the number of a card. `None` if no part has
    three letters.
    """
    parts: list[list[str]] = [[]]
    for word in text.split():
        if any(letter.isdigit() for letter in word):
            parts.append([])
        elif any(letter.isalpha() for letter in word):
            parts[-1].append(word)
        elif parts[-1]:
            parts.append([])
    longest = max((" ".join(part) for part in parts), key=len)
    has_letters = sum(letter.isalpha() for letter in longest) >= MIN_LETTERS
    return longest if has_letters else None
