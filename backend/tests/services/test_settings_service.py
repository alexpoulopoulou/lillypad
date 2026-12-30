from dataclasses import fields, replace

import pytest
from sqlalchemy.orm import Session

from backend.exceptions import ValidationError
from backend.models import AppSettings
from backend.repositories.setting import SettingRepository
from backend.services.settings import LIMITS, SettingsService


@pytest.fixture
def repository(session: Session) -> SettingRepository:
    return SettingRepository(session)


@pytest.fixture
def service(session: Session, repository: SettingRepository) -> SettingsService:
    return SettingsService(session, repository)


def test_defaults_count_when_nothing_is_saved(service: SettingsService) -> None:
    assert service.get() == AppSettings()


def test_saved_values_replace_the_defaults(
    service: SettingsService, session: Session
) -> None:
    changed = replace(AppSettings(), month_start_day=1, runway_months=3)
    service.save(changed)
    service.save(replace(changed, month_start_day=28))
    # The service committed, so this undoes nothing.
    session.rollback()

    assert service.get() == AppSettings(month_start_day=28, runway_months=3)


def test_only_changed_values_are_saved(
    service: SettingsService, repository: SettingRepository
) -> None:
    service.save(replace(AppSettings(), month_start_day=1))

    assert repository.get_values() == {"month_start_day": 1}


def test_saved_value_can_go_back_to_the_default(service: SettingsService) -> None:
    service.save(replace(AppSettings(), month_start_day=1))
    service.save(AppSettings())

    assert service.get() == AppSettings()


def test_every_setting_has_limits() -> None:
    assert LIMITS.keys() == {field.name for field in fields(AppSettings)}


@pytest.mark.parametrize("name", LIMITS)
def test_value_outside_its_limits_is_refused(
    service: SettingsService, repository: SettingRepository, name: str
) -> None:
    lowest, highest = LIMITS[name]
    for value in (lowest, highest):
        service.save(replace(AppSettings(), **{name: value}))
    before = repository.get_values()

    for value in (lowest - 1, highest + 1):
        with pytest.raises(ValidationError, match=f"from {lowest} to {highest}"):
            service.save(replace(AppSettings(), **{name: value}))

    assert repository.get_values() == before


def test_unknown_saved_key_is_ignored(
    service: SettingsService, repository: SettingRepository
) -> None:
    repository.set_value("removed_setting", 1)

    assert service.get() == AppSettings()
