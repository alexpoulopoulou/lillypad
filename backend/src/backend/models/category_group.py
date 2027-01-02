"""Groups of expense categories."""

from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base
from backend.models.mixins import PrimaryKeyMixin


class CategoryGroup(PrimaryKeyMixin, Base):
    """A broad name for several expense categories.

    Transactions have a category, and never a group. So the amounts of a group
    are always the sum of its categories.
    """

    __tablename__ = "category_group"

    name: Mapped[str] = mapped_column(unique=True)
