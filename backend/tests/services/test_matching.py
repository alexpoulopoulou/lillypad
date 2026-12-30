import pytest

from backend.models import RuleField, Transaction
from backend.services.matching import is_match, simplify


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
