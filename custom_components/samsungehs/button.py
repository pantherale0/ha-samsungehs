"""Samsung EHS buttons."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from pysamsungnasa.helpers import Address
from pysamsungnasa.protocol.enum import AddressClass

from .entity import SamsungEhsEntity

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigSubentry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import SamsungEhsDataUpdateCoordinator
    from .data import SamsungEhsConfigEntry

REFRESH_SETTINGS = "refresh_settings"


async def async_setup_entry(
    _: HomeAssistant,
    entry: SamsungEhsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the button platform."""
    for subentry in entry.subentries.values():
        if not isinstance(subentry.unique_id, str):
            continue
        if Address.parse(subentry.unique_id).class_id != AddressClass.INDOOR:
            continue
        async_add_entities(
            [
                SamsungEhsRefreshSettingsButton(
                    coordinator=entry.runtime_data.coordinator,
                    subentry=subentry,
                )
            ],
            config_subentry_id=subentry.subentry_id,
        )


class SamsungEhsRefreshSettingsButton(SamsungEhsEntity, ButtonEntity):
    """Read this device's settings now instead of waiting for the next poll."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = REFRESH_SETTINGS

    def __init__(
        self,
        coordinator: SamsungEhsDataUpdateCoordinator,
        subentry: ConfigSubentry,
    ) -> None:
        """Initialize the button."""
        super().__init__(
            coordinator, message=None, key=REFRESH_SETTINGS, subentry=subentry
        )

    async def async_press(self) -> None:
        """Read the settings of this device."""
        await self.coordinator.async_read_settings(self._device_address)
