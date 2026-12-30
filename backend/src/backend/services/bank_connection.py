"""Links the app to banks."""

import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from backend.exceptions import ValidationError
from backend.models import BankLink
from backend.models.bank_schemas import BankItem, BankLinkUrl, NewBankLink
from backend.repositories.bank_link import BankLinkRepository
from backend.services.enable_banking import EnableBankingClient

# How long the user has to sign in at the bank.
LINK_TIME = timedelta(hours=1)
# The law allows this much. Some banks allow less.
MAX_CONSENT = timedelta(days=180)


class BankConnectionService:
    """Links the app to banks."""

    def __init__(
        self,
        session: Session,
        client: EnableBankingClient,
        links: BankLinkRepository,
    ) -> None:
        self.session = session
        self.client = client
        self.links = links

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
