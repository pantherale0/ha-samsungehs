"""
Custom integration to integrate samsungehs with Home Assistant.

For more details about this integration, please refer to
https://github.com/pantherale0/samsungehs
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.const import CONF_DEVICE, CONF_HOST, CONF_PORT, Platform
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from pysamsungnasa import SamsungNasa
from pysamsungnasa.protocol.factory.messages.basic import (
    DbCodeMiComMainMessage,
    ProductModelName,
    SerialNumber,
)

from .const import DOMAIN, LOGGER
from .coordinator import (
    SamsungEhsDataUpdateCoordinator,
    SamsungEhsSettingsCoordinator,
)
from .data import SamsungEhsConfigEntry, SamsungEhsData
from .devices import async_trigger_discovered_device
from .services import async_register_services

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType
    from pysamsungnasa.device import NasaDevice

PLATFORMS: list[Platform] = [
    Platform.CLIMATE,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.WATER_HEATER,
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.SELECT,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the Samsung EHS component."""
    async_register_services(hass)
    return True


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SamsungEhsConfigEntry,
) -> bool:
    """Set up this integration using UI."""
    coordinator = SamsungEhsDataUpdateCoordinator(
        hass=hass,
        config_entry=entry,
        logger=LOGGER,
        name=DOMAIN,
        update_interval=timedelta(seconds=15),
    )
    settings_coordinator = SamsungEhsSettingsCoordinator(
        hass=hass,
        config_entry=entry,
        logger=LOGGER,
        name=f"{DOMAIN}_settings",
        update_interval=timedelta(minutes=15),
    )

    async def trigger_new_device(device: NasaDevice) -> None:
        await async_trigger_discovered_device(
            hass=hass,
            entry=entry,
            device=device,
        )

    client = SamsungNasa(
        config={
            "device_addresses": [
                subentry.unique_id for subentry in entry.subentries.values()
            ],
            "device_path": entry.data[CONF_DEVICE],
        },
        new_device_event_handler=trigger_new_device,
    )
    entry.runtime_data = SamsungEhsData(
        client=client,
        coordinator=coordinator,
        settings_coordinator=settings_coordinator,
    )

    try:
        # Ensure connection is established and basic info is read
        await client.start()
        for subentry in entry.subentries.values():
            if not subentry.unique_id:
                continue
            device = client.devices[subentry.unique_id]
            for attribute in (
                ProductModelName,
                SerialNumber,
                DbCodeMiComMainMessage,
            ):
                try:
                    await device.get_attribute(attribute, requires_read=True)
                except TimeoutError:
                    # Identity is useful metadata, not a requirement for setup.
                    # Stop probing this address after the first missed reply.
                    LOGGER.debug(
                        "Timed out reading %s from NASA device %s; continuing with "
                        "available metadata",
                        attribute.MESSAGE_NAME,
                        device.address,
                    )
                    break
    except Exception as ex:
        await client.stop()
        raise ConfigEntryNotReady from ex
    # Setup platforms first to populate a list of messages to retrieve
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: SamsungEhsConfigEntry,
) -> bool:
    """Handle removal of an entry."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.client.stop()
    return True


async def async_reload_entry(
    hass: HomeAssistant,
    entry: SamsungEhsConfigEntry,
) -> None:
    """Reload config entry."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(
    hass: HomeAssistant,
    entry: SamsungEhsConfigEntry,
) -> bool:
    """Migrate old entry."""
    if entry.version == 1:
        # In version 1, serialx was not used
        # In version 2, we now use the full URL as the connection string
        hass.config_entries.async_update_entry(
            entry,
            data={
                CONF_DEVICE: f"socket://{entry.data[CONF_HOST]}:{int(entry.data[CONF_PORT])}",
            },
            unique_id=f"socket://{entry.data[CONF_HOST]}:{int(entry.data[CONF_PORT])}",
            version=2,
        )
        return True
    return False
