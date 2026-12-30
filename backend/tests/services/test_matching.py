import pytest

from backend.models import RuleField, Transaction
from backend.services.matching import is_match, simplify, suggest_pattern


@pytest.mark.parametrize("text", ["Καφές", "ΚΑΦΕΣ", "καφες", "  ΚΑΦΈΣ "])
def test_case_and_accents_do_not_count(text: str) -> None:
    assert simplify(text) == simplify("καφές")


def test_spaces_are_joined() -> None:
    assert simplify("Corner \n  SHOP") == "corner shop"


@pytest.mark.parametrize(
    ("field", "in_description", "in_counterparty"),
    [
        (RuleField.ANY, True, True),
        (RuleField.DESCRIPTION, True, False),
        (RuleField.COUNTERPARTY, False, True),
    ],
)
def test_fields(field: RuleField, in_description: bool, in_counterparty: bool) -> None:
    description = Transaction(description="Το ΦΟΥΡΝΟΣ 12", counterparty=None)
    counterparty = Transaction(description="", counterparty="Φούρνος Α.Ε.")

    assert is_match("φούρνος", field, description) is in_description
    assert is_match("φούρνος", field, counterparty) is in_counterparty
    assert not is_match("bakery", field, description)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Corner Shop", "Corner Shop"),
        ("CORNER  SHOP 0123 12/05", "CORNER SHOP"),
        ("A12 - ΦΟΥΡΝΟΣ * GR", "ΦΟΥΡΝΟΣ"),
        ("AB 12", None),
        ("123 456", None),
        ("", None),
    ],
)
def test_suggested_pattern(text: str, expected: str | None) -> None:
    assert suggest_pattern(text) == expected
