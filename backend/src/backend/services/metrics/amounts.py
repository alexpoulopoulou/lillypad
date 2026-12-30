"""Amounts that are split by scope."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from backend.models import Scope


@dataclass(frozen=True)
class ScopedAmount:
    """An amount in cents, split into business and private."""

    business: int = 0
    private: int = 0

    @classmethod
    def sum(cls, amounts: Iterable[tuple[Scope, int]]) -> ScopedAmount:
        """Add up amounts by their scope."""
        totals = dict.fromkeys(Scope, 0)
        for scope, amount in amounts:
            totals[scope] += amount
        return cls(business=totals[Scope.BUSINESS], private=totals[Scope.PRIVATE])

    @property
    def total(self) -> int:
        """Both scopes together."""
        return self.business + self.private

    def __sub__(self, other: ScopedAmount) -> ScopedAmount:
        return ScopedAmount(
            self.business - other.business, self.private - other.private
        )


def average(total: int, count: int) -> int:
    """Divide and round to the nearest cent. Half a cent is rounded up."""
    return (2 * total + count) // (2 * count)
