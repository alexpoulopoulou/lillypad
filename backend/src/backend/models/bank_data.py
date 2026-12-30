"""The parts of the answers of Enable Banking that the app uses."""

from pydantic import BaseModel, ConfigDict


class BankData(BaseModel):
    """Base of the answers. Its errors never hold the data of the bank."""

    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)


class Bank(BankData):
    """A bank that can be linked.

    Attributes:
        psu_types: The kinds of customer it can sign in: personal, business.
        maximum_consent_validity: How long a consent can last, in seconds.
    """

    name: str
    country: str
    psu_types: list[str]
    maximum_consent_validity: int


class BankList(BankData):
    """The banks of a country."""

    aspsps: list[Bank]
