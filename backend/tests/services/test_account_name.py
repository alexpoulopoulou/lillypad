import pytest
from fake_bank import make_account_data

from backend.models.bank_data import AccountData
from backend.services.bank_connection import _make_name


@pytest.mark.parametrize(
    ("details", "product", "name"),
    [
        ("Everyday        ", None, "Everyday"),
        ("My  daily\taccount", "Current", "My daily account"),
        ("   ", "Current ", "Current"),
        (None, None, "Test Bank"),
    ],
)
def test_extra_spaces_are_removed(
    details: str | None, product: str | None, name: str
) -> None:
    data = make_account_data("one", details=details, product=product, account_id=None)

    assert _make_name(AccountData.model_validate(data), "Test Bank") == name
