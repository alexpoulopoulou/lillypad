"""Tables, and the request and response schemas.

Import every table here, so migrations can find it.
"""

from backend.models.account import Account, Scope
from backend.models.base import Base

__all__ = ["Account", "Base", "Scope"]
