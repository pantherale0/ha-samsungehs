"""Lifecycle of entities gated by an explicit device setting."""

from unittest.mock import MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_registry import RegistryEntryDisabler
from pysamsungnasa.protocol.enum import InFsv3011EnableDhw as InFsv3011EnableDhwEnum
from pysamsungnasa.protocol.factory.messages.indoor import InFsv3011EnableDhw
from pytest_homeassistant.common import MockConfigEntry

from custom_components.samsungehs.const import DOMAIN

from . import Report

pytestmark = pytest.mark.platforms("sensor", "water_heater")

DHW_ENTITIES = (
    ("sensor", "dhw_tank_temperature"),
    ("sensor", "compressor_dhw_standard_temperature"),
    ("sensor", "dhw_min_operating_time"),
    ("sensor", "dhw_max_operating_time"),
    ("water_heater", "dhw"),
)


def _registry_entry(
    registry: er.EntityRegistry, domain: str, key: str
) -> er.RegistryEntry | None:
    """Find a DHW entity using its stable integration unique ID."""
    entity_id = registry.async_get_entity_id(domain, DOMAIN, f"200000_200000_{key}")
    return registry.async_get(entity_id) if entity_id is not None else None


async def test_disabled_before_first_setup_does_not_register_dhw(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_nasa: MagicMock,
) -> None:
    """An explicit disabled setting prevents first-time DHW entity creation."""
    device = mock_nasa.return_value.devices["200000"]
    device.attributes[InFsv3011EnableDhw.MESSAGE_ID] = InFsv3011EnableDhw(
        value=InFsv3011EnableDhwEnum.NO
    )
    mock_config_entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    assert all(
        _registry_entry(registry, domain, key) is None for domain, key in DHW_ENTITIES
    )


async def test_registered_dhw_entities_disable_and_restore(
    hass: HomeAssistant,
    integration: MockConfigEntry,
    report: Report,
) -> None:
    """Disabled features disable existing entities and enabled features restore them."""
    registry = er.async_get(hass)
    entries = {
        (domain, key): _registry_entry(registry, domain, key)
        for domain, key in DHW_ENTITIES
    }
    assert all(entry is not None for entry in entries.values())
    original_unique_ids = {
        key: entry.unique_id for key, entry in entries.items() if entry is not None
    }

    report("200000", InFsv3011EnableDhw.MESSAGE_ID, "00")
    await hass.async_block_till_done()

    for domain, key in DHW_ENTITIES:
        entry = _registry_entry(registry, domain, key)
        assert entry is not None
        assert entry.disabled_by is RegistryEntryDisabler.INTEGRATION
        assert hass.states.get(entry.entity_id) is None

    report("200000", InFsv3011EnableDhw.MESSAGE_ID, "02")
    await hass.async_block_till_done()

    for domain, key in DHW_ENTITIES:
        entry = _registry_entry(registry, domain, key)
        assert entry is not None
        assert entry.disabled_by is None
        assert entry.unique_id == original_unique_ids[(domain, key)]
        assert hass.states.get(entry.entity_id) is not None


async def test_user_disabled_entity_stays_disabled_when_feature_returns(
    hass: HomeAssistant,
    integration: MockConfigEntry,
    report: Report,
) -> None:
    """Feature changes never override an explicit user disable choice."""
    registry = er.async_get(hass)
    entry = _registry_entry(registry, "water_heater", "dhw")
    assert entry is not None
    registry.async_update_entity(
        entry.entity_id, disabled_by=RegistryEntryDisabler.USER
    )
    await hass.async_block_till_done()

    report("200000", InFsv3011EnableDhw.MESSAGE_ID, "00")
    await hass.async_block_till_done()
    report("200000", InFsv3011EnableDhw.MESSAGE_ID, "02")
    await hass.async_block_till_done()

    entry = _registry_entry(registry, "water_heater", "dhw")
    assert entry is not None
    assert entry.disabled_by is RegistryEntryDisabler.USER
    assert hass.states.get(entry.entity_id) is None


async def test_integration_disabled_entity_respects_new_entity_preference(
    hass: HomeAssistant,
    integration: MockConfigEntry,
    report: Report,
) -> None:
    """Do not restore an integration-disabled entity against entry preferences."""
    registry = er.async_get(hass)
    entry = _registry_entry(registry, "water_heater", "dhw")
    assert entry is not None

    report("200000", InFsv3011EnableDhw.MESSAGE_ID, "00")
    await hass.async_block_till_done()
    hass.config_entries.async_update_entry(integration, pref_disable_new_entities=True)
    await hass.async_block_till_done()
    report("200000", InFsv3011EnableDhw.MESSAGE_ID, "02")
    await hass.async_block_till_done()

    entry = _registry_entry(registry, "water_heater", "dhw")
    assert entry is not None
    assert entry.disabled_by is RegistryEntryDisabler.INTEGRATION
    assert hass.states.get(entry.entity_id) is None
