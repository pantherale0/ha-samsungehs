"""Water heater operation, readings and service writes."""

from unittest.mock import MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_registry import RegistryEntryDisabler
from pysamsungnasa.protocol.enum import DhwOpMode
from pysamsungnasa.protocol.factory.messages.indoor import (
    DhwTargetTemperature,
    InDhwOpMode,
    InDhwWaterHeaterPower,
)

from custom_components.samsungehs.water_heater import SamsungEhsWaterHeater

from . import VERIFIED_WRITE, Report, entity_id

pytestmark = [
    pytest.mark.usefixtures("indoor_reports"),
    pytest.mark.platforms("water_heater"),
]


async def test_readings(hass: HomeAssistant) -> None:
    """The HA entity exposes reported current and target temperatures."""
    state = hass.states.get(entity_id(hass, "water_heater", "dhw"))
    assert state.attributes["current_temperature"] == 37.4
    assert state.attributes["temperature"] == 50.0
    assert state.state == "eco"


@pytest.mark.parametrize("enabled_value", ["01", "02"])
async def test_enabled_dhw_can_be_off(
    hass: HomeAssistant, report: Report, enabled_value: str
) -> None:
    """An enabled DHW feature with power off is off, not unavailable."""
    report("200000", 0x4097, enabled_value)
    report("200000", 0x4065, "00")
    await hass.async_block_till_done()
    assert hass.states.get(entity_id(hass, "water_heater", "dhw")).state == "off"


async def test_disabled_dhw_disables_registered_entity(
    hass: HomeAssistant, report: Report
) -> None:
    """An explicit FSV 3011 disabled value disables its existing entity."""
    report("200000", 0x4097, "00")
    await hass.async_block_till_done()
    water_heater_id = entity_id(hass, "water_heater", "dhw")
    assert hass.states.get(water_heater_id) is None
    registry_entry = er.async_get(hass).async_get(water_heater_id)
    assert registry_entry.disabled_by is RegistryEntryDisabler.INTEGRATION


async def test_temperature(hass: HomeAssistant, mock_nasa: MagicMock) -> None:
    """HA's set-temperature action writes a NASA request."""
    await hass.services.async_call(
        "water_heater",
        "set_temperature",
        {"entity_id": entity_id(hass, "water_heater", "dhw"), "temperature": 50},
        blocking=True,
    )
    device = mock_nasa.return_value.devices["200000"]
    device.write_attributes_confirmed.assert_awaited_once_with(
        {DhwTargetTemperature: 50}, **VERIFIED_WRITE
    )


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("eco", DhwOpMode.ECO),
        ("heat_pump", DhwOpMode.STANDARD),
        ("performance", DhwOpMode.POWER),
        ("electric", DhwOpMode.FORCE),
    ],
)
async def test_operation(
    hass: HomeAssistant, mock_nasa: MagicMock, mode: str, expected: DhwOpMode
) -> None:
    """Selecting an operation powers DHW on and writes the correct enum."""
    await hass.services.async_call(
        "water_heater",
        "set_operation_mode",
        {"entity_id": entity_id(hass, "water_heater", "dhw"), "operation_mode": mode},
        blocking=True,
    )
    device = mock_nasa.return_value.devices["200000"]
    device.write_attributes_confirmed.assert_awaited_once_with(
        {InDhwWaterHeaterPower: True, InDhwOpMode: expected}, **VERIFIED_WRITE
    )


@pytest.mark.parametrize(
    ("action", "value"),
    [("turn_on", True), ("turn_off", False), ("set_operation_mode", False)],
)
async def test_power(
    hass: HomeAssistant, mock_nasa: MagicMock, action: str, *, value: bool
) -> None:
    """Both the off operation and explicit power actions reach the device."""
    data = {"entity_id": entity_id(hass, "water_heater", "dhw")}
    if action == "set_operation_mode":
        data["operation_mode"] = "off"
    await hass.services.async_call("water_heater", action, data, blocking=True)
    device = mock_nasa.return_value.devices["200000"]
    device.write_attributes_confirmed.assert_awaited_once_with(
        {InDhwWaterHeaterPower: value}, **VERIFIED_WRITE
    )


@pytest.mark.parametrize(
    ("power", "expected_state"),
    [(None, "unknown"), ("00", "off"), ("01", "eco")],
)
@pytest.mark.parametrize("null_value", [False, True])
async def test_state_unknown_until_power_read(
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    power: str | None,
    expected_state: str,
    *,
    null_value: bool,
) -> None:
    """DHW power that has not been read yet is unknown, not "off"."""
    device = mock_nasa.return_value.devices["200000"]
    if power is not None:
        report("200000", 0x4065, power)
    elif null_value:
        report("200000", 0x4065, None)
    else:
        device.attributes.pop(0x4065)
    report("200000", 0x4237, "0176")
    await hass.async_block_till_done()
    assert (
        hass.states.get(entity_id(hass, "water_heater", "dhw")).state == expected_state
    )


def test_no_deprecated_temperature_members() -> None:
    """The entity provides the native_ temperature members Home Assistant expects."""
    deprecated = {"_attr_temperature_unit", "current_temperature", "target_temperature"}
    assert not deprecated & vars(SamsungEhsWaterHeater).keys()
