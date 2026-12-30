"""Links to a bank that were started."""

from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.models.mixins import PrimaryKeyMixin


class BankLink(PrimaryKeyMixin, Base):
    """A link to a bank that waits for the user to come back from the bank.

    Attributes:
        state: A random value that the bank sends back. It shows that the answer
            belongs to a link that this app started, and it works only once.
    """

    __tablename__ = "bank_link"

    state: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
