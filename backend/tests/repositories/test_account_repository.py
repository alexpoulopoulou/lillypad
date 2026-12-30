import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import Account, Scope
from backend.repositories.account import AccountRepository


def test_account_can_be_saved_and_read_back(session: Session) -> None:
    repository = AccountRepository(session)
    account = Account(name="Main", bank="Test Bank", scope=Scope.PRIVATE)
    account_id = repository.save(account).id
    session.expunge_all()

    saved = repository.get_by_id(account_id)

    assert saved is not None
    assert (saved.name, saved.bank, saved.scope) == ("Main", "Test Bank", Scope.PRIVATE)
    assert saved.currency == "EUR"
    assert saved.bank_account_id is None


def test_bank_account_id_is_unique(session: Session) -> None:
    repository = AccountRepository(session)
    values = {"bank": "Test Bank", "scope": Scope.PRIVATE, "bank_account_id": "1"}
    repository.save(Account(name="One", **values))

    with pytest.raises(IntegrityError, match="uq_account_bank_account_id"):
        repository.save(Account(name="Two", **values))


def test_database_refuses_an_unknown_scope(session: Session) -> None:
    account = Account(name="Main", bank="Test Bank", scope=Scope.PRIVATE)
    AccountRepository(session).save(account)

    with pytest.raises(IntegrityError, match="ck_account_scope"):
        session.execute(text("update account set scope = 'other'"))
