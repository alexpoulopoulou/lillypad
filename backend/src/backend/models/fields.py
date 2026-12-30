"""Column types that several tables share."""

from datetime import date
from typing import Annotated

from pydantic import Field, StringConstraints
from sqlalchemy import BigInteger
from sqlalchemy.orm import mapped_column

type Cents = Annotated[int, mapped_column(BigInteger)]
"""An amount of money in cents. Money is never stored as a fraction."""

type AppDate = Annotated[date, Field(ge=date(2000, 1, 1), le=date(2099, 12, 31))]
"""A date in a request. The limits stop a typing mistake in the year."""

type AppText = Annotated[
    str,
    # The database can't store the character with the code zero.
    StringConstraints(strip_whitespace=True, max_length=500, pattern=r"^[^\x00]*$"),
]
"""A text in a request, without the spaces around it."""

type Amount = Annotated[int, Field(ge=-1_000_000_000_00, le=1_000_000_000_00)]
"""An amount in a request, in cents. The limits are a billion euros."""
