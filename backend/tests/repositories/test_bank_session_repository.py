from datetime import UTC, datetime

from sqlalchemy.orm import Session

from backend.models import Account, BankSession, BankSessionStatus, Scope
from backend.repositories.account import AccountRepository
from backend.repositories.bank_session import BankSessionRepository

VALID_UNTIL = datetime(2026, 6, 30, 12, tzinfo=UTC)


def test_account_can_be_linked_to_a_session(session: Session) -> None:
    accounts = AccountRepository(session)
    bank_sessions = BankSessionRepository(session)
    account = Account(name="Main", bank="Test Bank", scope=Scope.PRIVATE)
    account_id = accounts.save(account).id
    consent = bank_sessions.save(
        BankSession(provider_session_id="1", bank="Test Bank", valid_until=VALID_UNTIL)
    )
    account.bank_session_id = consent.id
    accounts.flush()
    session.expunge_all()

    linked = accounts.get_by_id(account_id)
    assert linked is not None and linked.bank_session_id is not None
    saved = bank_sessions.get_by_id(linked.bank_session_id)

    assert saved is not None
    assert saved.status is BankSessionStatus.ACTIVE
    assert saved.valid_until == VALID_UNTIL


def test_account_stays_when_its_session_is_deleted(session: Session) -> None:
    accounts = AccountRepository(session)
    bank_sessions = BankSessionRepository(session)
    consent = bank_sessions.save(
        BankSession(provider_session_id="1", bank="Test Bank", valid_until=VALID_UNTIL)
    )
    account = accounts.save(
        Account(
            name="Main",
            bank="Test Bank",
            scope=Scope.PRIVATE,
            bank_session_id=consent.id,
        )
    )

    bank_sessions.delete(consent)
    session.refresh(account)

    assert account.bank_session_id is None
