"""Reads and changes the settings."""

from dataclasses import asdict, fields

from sqlalchemy.orm import Session

from backend.exceptions import ValidationError
from backend.models import AppSettings
from backend.repositories.setting import SettingRepository

LIMITS = {
    "income_tax_rate_bp": (0, 10_000),
    "tax_prepayment_rate_bp": (0, 10_000),
    "runway_months": (1, 60),
    # Every month has these days, also February.
    "month_start_day": (1, 28),
}


class SettingsService:
    """Reads and changes the settings."""

    def __init__(self, session: Session, repository: SettingRepository) -> None:
        self.session = session
        self.repository = repository

    def get(self) -> AppSettings:
        """Return the settings, with the default of each one that is not saved."""
        saved = self.repository.get_values()
        names = {field.name for field in fields(AppSettings)}
        return AppSettings(**{key: saved[key] for key in names & saved.keys()})

    def save(self, settings: AppSettings) -> AppSettings:
        """Save the settings that are different from the current ones.

        Raises:
            ValidationError: If a value is outside its limits. Nothing is saved.
        """
        new = asdict(settings)
        for name, (lowest, highest) in LIMITS.items():
            if not lowest <= new[name] <= highest:
                label = name.removesuffix("_bp").replace("_", " ")
                raise ValidationError(
                    f"The {label} must be from {lowest} to {highest}."
                )
        current = asdict(self.get())
        for name, value in new.items():
            if value != current[name]:
                self.repository.set_value(name, value)
        self.session.commit()
        return settings
