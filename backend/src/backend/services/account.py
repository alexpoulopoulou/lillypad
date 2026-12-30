"""Changes the accounts."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.exceptions import AccountNotFoundError
from backend.models.account_schemas import AccountInput, AccountItem
from backend.repositories.account import AccountRepository
from backend.repositories.transaction import TransactionRepository


class AccountService:
    """Changes the accounts."""

    def __init__(
        self,
        session: Session,
        accounts: AccountRepository,
        transactions: TransactionRepository,
    ) -> None:
        self.session = session
        self.accounts = accounts
        self.transactions = transactions

    def change(self, account_id: UUID, values: AccountInput) -> AccountItem:
        """Change the name and the scope of an account.

        A new scope also counts for the transactions that only had the scope of
        the account.

        Raises:
            AccountNotFoundError: If the account does not exist.
        """
        account = self.accounts.get_by_id(account_id)
        if account is None:
            raise AccountNotFoundError
        if account.scope is not values.scope:
            self.transactions.change_account_scope(account_id, values.scope)
        account.name, account.scope = values.name, values.scope
        self.session.commit()
        return AccountItem.model_validate(account)
