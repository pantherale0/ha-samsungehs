"""Select actions expose stable labels and preserve actual enum encodings."""

from unittest.mock import MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pysamsungnasa.protocol.enum import (
    DataType,
    DhwReferenceTemp,
    InFsv2041WaterLawTypeHeating,
    InFsv2093,
    InFsv4011,
    InFsv4021,
    InFsv4022,
    InFsv4041,
    InUseThermostat,
)

from . import Report, entity_id

pytestmark = [pytest.mark.usefixtures("integration"), pytest.mark.platforms("select")]


@pytest.mark.parametrize(
    ("key", "message_id", "raw", "label", "enum_class"),
    [
        ("temperature_reference", 16495, "00", "room", DhwReferenceTemp),
        ("temperature_reference", 16495, "01", "water_out", DhwReferenceTemp),
        ("water_law_type_heating", 16531, "01", "floor", InFsv2041WaterLawTypeHeating),
        ("water_law_type_heating", 16531, "02", "fcu", InFsv2041WaterLawTypeHeating),
        ("use_thermostat_zone_1", 16533, "00", "not_used", InUseThermostat),
        ("use_thermostat_zone_1", 16533, "01", "thermostat_only", InUseThermostat),
        ("remote_controller_room_temp_control", 16679, "01", "room_temp_only", InFsv2093),
        ("remote_controller_room_temp_control", 16679, "02", "wl_interlink_pump1", InFsv2093),
        ("remote_controller_room_temp_control", 16679, "03", "wl_interlink_pump2", InFsv2093),
        ("remote_controller_room_temp_control", 16679, "04", "wl_interlink_pump3", InFsv2093),
        ("fsv4011_heat_dhw_priority", 0x409E, "00", "dhw", InFsv4011),
        ("fsv4011_heat_dhw_priority", 0x409E, "01", "heating", InFsv4011),
        ("fsv4021_backup_heater_application", 0x409F, "01", "buh_two_step", InFsv4021),
        ("fsv4022_buh_bsh_priority", 0x40A0, "02", "bsh_priority", InFsv4022),
        ("fsv4041_mixing_valve_application", 0x40C0, "02", "water_law_control", InFsv4041),
    ],
)
async def test_enum(
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    key: str,
    message_id: int,
    raw: str,
    label: str,
    enum_class: type,
) -> None:
    """Selecting an option sends the matching library enum member."""
    target = entity_id(hass, "select", key)
    assert hass.states.get(target).state == "unknown"
    report("200000", message_id, raw)
    await hass.async_block_till_done()
    assert hass.states.get(target).state == label
    await hass.services.async_call(
        "select", "select_option", {"entity_id": target, "option": label}, blocking=True
    )
    call = mock_nasa.return_value.devices["200000"].write_attribute.await_args
    assert message_id == call.args[0].MESSAGE_ID
    assert call.kwargs["value"] is enum_class(int(raw, 16))
    assert call.kwargs["value"].value == int(raw, 16)
    assert call.kwargs["mode"] == DataType.REQUEST


async def test_invalid_option(hass: HomeAssistant, mock_nasa: MagicMock) -> None:
    """The service rejects options not advertised by the entity."""
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "select",
            "select_option",
            {
                "entity_id": entity_id(hass, "select", "temperature_reference"),
                "option": "invalid",
            },
            blocking=True,
        )
    mock_nasa.return_value.devices["200000"].write_attribute.assert_not_awaited()


@pytest.mark.parametrize("payload", [None, "7f"])
async def test_unknown_enum(
    hass: HomeAssistant, report: Report, payload: str | None
) -> None:
    """Absent and unrecognized enum values publish unknown without crashing."""
    report("200000", 0x406F, payload)
    await hass.async_block_till_done()
    assert (
        hass.states.get(entity_id(hass, "select", "temperature_reference")).state
        == "unknown"
    )
