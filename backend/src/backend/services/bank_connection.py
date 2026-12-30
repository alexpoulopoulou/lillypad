"""Links the app to banks."""

import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from backend.exceptions import BankLinkError, BankLinkReason, ValidationError
from backend.models import Account, BankLink, BankSession, Scope
from backend.models.bank_data import AccountData, ConsentData
from backend.models.bank_schemas import BankItem, BankLinkUrl, NewBankLink
from backend.repositories.account import AccountRepository
from backend.repositories.bank_link import BankLinkRepository
from backend.repositories.bank_session import BankSessionRepository
from backend.services.enable_banking import (
    CURRENCY,
    EnableBankingClient,
    clean_text,
)

# How long the user has to sign in at the bank.
LINK_TIME = timedelta(hours=1)
# The law allows this much. Some banks allow less.
MAX_CONSENT = timedelta(days=180)
# The code for an account with several currencies, or an unknown one.
NO_CURRENCY = "XXX"


class BankConnectionService:
    """Links the app to banks."""

    def __init__(
        self,
        session: Session,
        client: EnableBankingClient,
        links: BankLinkRepository,
        sessions: BankSessionRepository,
        accounts: AccountRepository,
    ) -> None:
        self.session = session
        self.client = client
        self.links = links
        self.sessions = sessions
        self.accounts = accounts

    def list_banks(self, country: str) -> list[BankItem]:
        """Return the banks of a country that can be linked.

        Raises:
            BankConnectionError: If Enable Banking doesn't answer.
        """
        banks = self.client.list_banks(country)
        return [BankItem.model_validate(bank) for bank in banks]

    def start(self, new: NewBankLink, now: datetime) -> BankLinkUrl:
        """Start to link a bank, and return the URL where the user signs in.

        Raises:
            ValidationError: If the bank can't be linked.
            BankConnectionError: If Enable Banking doesn't answer.
        """
        banks = {bank.name: bank for bank in self.client.list_banks(new.country)}
        bank = banks.get(new.bank)
        if bank is None:
            raise ValidationError("This bank can't be linked. Check its exact name.")
        longest = timedelta(seconds=bank.maximum_consent_validity)
        state = secrets.token_urlsafe(32)
        url = self.client.start_authorization(
            bank=bank.name,
            country=bank.country,
            customer_type=new.customer_type,
            state=state,
            valid_until=now + min(MAX_CONSENT, longest),
        )
        self.links.delete_expired(now)
        self.links.save(BankLink(state=state, expires_at=now + LINK_TIME))
        self.session.commit()
        return BankLinkUrl(url=url)

    def finish(self, state: str, code: str | None, now: datetime) -> None:
        """Finish a link after the user comes back from the bank.

        Args:
            state: The value that the link was started with.
            code: The code to get the consent with. `None` if the bank refused.
            now: The current time.

        Raises:
            BankLinkError: If the state is wrong, used or expired, the bank
                refused, or there is no account to read.
            BankConnectionError: If Enable Banking doesn't answer.
        """
        expires_at = self.links.take(state)
        # Commit now, so the state is used even if the rest fails.
        self.session.commit()
        if expires_at is None or expires_at <= now:
            raise BankLinkError(
                BankLinkReason.EXPIRED, "This link is not valid any more. Start again."
            )
        if code is None:
            raise BankLinkError(
                BankLinkReason.REFUSED, "The bank did not give access. Start again."
            )
        self._save(self.client.finish_authorization(code))
        self.session.commit()

    def _save(self, consent: ConsentData) -> None:
        shared = [item for item in consent.accounts if _can_be_read(item)]
        if not shared:
            raise BankLinkError(
                BankLinkReason.NO_ACCOUNT,
                "The bank shared no account in euros. Check that your accounts are "
                "linked to the application at Enable Banking.",
            )
        bank_session = self.sessions.save(
            BankSession(
                provider_session_id=consent.session_id,
                bank=consent.aspsp.name,
                valid_until=consent.access.valid_until,
            )
        )
        existing = {
            account.identification_hash: account for account in self.accounts.list_all()
        }
        for item in shared:
            # An account that was linked before keeps its name, scope and data.
            account = existing.get(item.identification_hash)
            if account is None:
                account = Account(
                    name=_make_name(item, consent.aspsp.name),
                    bank=consent.aspsp.name,
                    scope=_guess_scope(item, consent.psu_type),
                    identification_hash=item.identification_hash,
                )
                existing[item.identification_hash] = account
            account.bank_account_id = str(item.uid)
            account.bank_session_id = bank_session.id
            self.accounts.save(account)
        self.sessions.close_unused()


def _can_be_read(item: AccountData) -> bool:
    return item.uid is not None and item.currency in (CURRENCY, NO_CURRENCY)


def _make_name(item: AccountData, bank: str) -> str:
    """Make a first name for an account, which the user can change."""
    # Some banks fill the end of a name with spaces.
    names = (clean_text(text or "") for text in (item.details, item.product))
    name = next(filter(None, names), bank)
    iban = item.account_id.iban if item.account_id else None
    return f"{name} {iban[-4:]}" if iban else name


def _guess_scope(item: AccountData, customer_type: str) -> Scope:
    if item.usage is not None:
        return Scope.BUSINESS if item.usage == "ORGA" else Scope.PRIVATE
    return Scope.BUSINESS if customer_type == "business" else Scope.PRIVATE
