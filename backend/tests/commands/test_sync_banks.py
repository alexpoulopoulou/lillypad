from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from factories import make_account, save
from fake_bank import PRIVATE_KEY, FakeEnableBanking
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from backend.commands.sync_banks import main, report, sync
from backend.models import BankSession
from backend.models.bank_schemas import AccountSync
from backend.services.enable_banking import EnableBankingClient

# It is already 21 March in Athens.
NOW = datetime(2026, 3, 20, 23, tzinfo=UTC)


def test_sync(session: Session, database: Engine, bank: FakeEnableBanking) -> None:
    bank_session = BankSession(
        provider_session_id="1", bank="Test", valid_until=NOW + timedelta(days=1)
    )
    save(session, bank_session)
    account = make_account()
    account.bank_account_id = bank.open_account("one")
    account.bank_session_id = bank_session.id
    save(session, account)
    client = EnableBankingClient("test-app", PRIVATE_KEY, "", bank)

    (result,) = sync(session, database, client, NOW)

    assert result.error is None
    assert bank.periods == [("2026-03-10", "2026-03-21")]
    assert account.last_synced_at == NOW


def make_result(added: int, error: str | None) -> AccountSync:
    return AccountSync(
        account_id=uuid4(), name="Private name", added=added, error=error
    )


def test_report_has_only_numbers(capsys: pytest.CaptureFixture[str]) -> None:
    report([make_result(2, None), make_result(3, None)])

    assert capsys.readouterr().out == "Accounts: 2. New transactions: 5. Failed: 0.\n"


def test_failed_account_fails_the_run(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as error:
        report([make_result(2, None), make_result(0, "Private reason")])

    output = capsys.readouterr().out + str(error.value)
    assert "Failed: 1." in output
    assert "Private" not in output


def test_missing_bank_settings_are_reported(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # A developer can have an .env file with these settings.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/unused")
    for name in ("APP_ID", "PRIVATE_KEY", "REDIRECT_URI"):
        monkeypatch.setenv(f"ENABLE_BANKING_{name}", "")

    with pytest.raises(SystemExit, match="not set up"):
        main()
