"""Column types that several tables share."""

from typing import Annotated

from sqlalchemy import BigInteger
from sqlalchemy.orm import mapped_column

type Cents = Annotated[int, mapped_column(BigInteger)]
"""An amount of money in cents. Money is never stored as a fraction."""
