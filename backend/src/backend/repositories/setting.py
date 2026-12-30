"""Queries on the settings."""

from sqlalchemy import select

from backend.models import Setting
from backend.repositories.base import BaseRepository


class SettingRepository(BaseRepository[Setting]):
    """Repository of the settings."""

    model = Setting

    def get_values(self) -> dict[str, int]:
        """Return the saved values by key."""
        rows = self.session.scalars(select(Setting))
        return {setting.key: setting.value for setting in rows}

    def set_value(self, key: str, value: int) -> None:
        """Save the value of one setting."""
        query = select(Setting).where(Setting.key == key)
        setting = self.session.scalar(query) or Setting(key=key)
        setting.value = value
        self.save(setting)
