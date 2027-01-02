"""Finds the transfers between own accounts."""

from collections import defaultdict
from collections.abc import Iterable, Iterator

from sqlalchemy.orm import Session

from backend.models import Transaction
from backend.repositories.transaction import TransactionRepository

MAX_DAYS = 3


class TransferService:
    """Finds the transfers between own accounts."""

    def __init__(self, session: Session, transactions: TransactionRepository) -> None:
        self.session = session
        self.transactions = transactions

    def detect(self) -> int:
        """Pair the transactions that are the two sides of a transfer.

        They have the same amount with the opposite sign, in two accounts, and
        at most three days between them. The closest dates are paired first, and
        each transaction is in one pair only.

        Returns:
            How many pairs were found.
        """
        items = [
            item for item in self.transactions.list_unpaired() if _can_be_transfer(item)
        ]
        pairs = sorted(
            _find_candidates(items),
            key=lambda pair: (
                _days_between(*pair),
                pair[0].booking_date,
                pair[0].id,
                pair[1].id,
            ),
        )
        count = 0
        for sent, received in pairs:
            if sent.transfer_pair_id is None and received.transfer_pair_id is None:
                sent.transfer_pair_id, received.transfer_pair_id = received.id, sent.id
                sent.is_transfer = received.is_transfer = True
                count += 1
        self.session.commit()
        return count


def _can_be_transfer(item: Transaction) -> bool:
    """Tell if a transaction can be one side of a transfer between accounts.

    A category that was chosen by hand says that it is income or an expense.
    """
    if "is_transfer" in item.hand_set_fields:
        return item.is_transfer
    # A withdrawal. Its other side is cash, and not in an account.
    if item.is_transfer:
        return False
    has_chosen_category = (
        item.category_id is not None and "category_id" in item.hand_set_fields
    )
    return not has_chosen_category and not item.is_tax_payment


def _find_candidates(
    items: Iterable[Transaction],
) -> Iterator[tuple[Transaction, Transaction]]:
    """Give every sent and received transaction that could belong together."""
    received = defaultdict(list)
    sent = []
    for item in items:
        if item.amount > 0:
            received[item.currency, item.amount].append(item)
        elif item.amount < 0:
            sent.append(item)
    for item in sent:
        for other in received[item.currency, -item.amount]:
            is_other_account = item.account_id != other.account_id
            if is_other_account and _days_between(item, other) <= MAX_DAYS:
                yield item, other


def _days_between(one: Transaction, other: Transaction) -> int:
    return abs((one.booking_date - other.booking_date).days)
