"""Routes of the settings."""

from fastapi import APIRouter

from backend.api.deps import SettingsServiceDep
from backend.models.setting_schemas import SettingValues

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
def get_settings(service: SettingsServiceDep) -> SettingValues:
    """Return every setting."""
    return SettingValues.model_validate(service.get())


@router.put("")
def change_settings(
    service: SettingsServiceDep, values: SettingValues
) -> SettingValues:
    """Replace every setting. The limits are checked by the service."""
    return SettingValues.model_validate(service.save(values.to_settings()))
