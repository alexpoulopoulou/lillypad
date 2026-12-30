"""Column types that several tables share."""

from datetime import date
from typing import Annotated

from pydantic import Field
from sqlalchemy import BigInteger
from sqlalchemy.orm import mapped_column

type Cents = Annotated[int, mapped_column(BigInteger)]
"""An amount of money in cents. Money is never stored as a fraction."""

type AppDate = Annotated[date, Field(ge=date(2000, 1, 1), le=date(2099, 12, 31))]
"""A date in a request. The limits stop a typing mistake in the year."""
