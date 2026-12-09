"""Climate states and actions follow the device's temperature-control source."""

from unittest.mock import MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pysamsungnasa.protocol.enum import InOperationMode, InOperationPower
from pysamsungnasa.protocol.factory.messages import MESSAGE_PARSERS, indoor
from pysamsungnasa.protocol.factory.messages.outdoor import (
    OutdoorOperationStatusMessage,
)

from . import VERIFIED_WRITE, Report, entity_id

pytestmark = [
    pytest.mark.usefixtures("indoor_reports"),
    pytest.mark.platforms("climate"),
]


@pytest.mark.parametrize(
    (
        "thermostat1",
        "thermostat2",
        "operation",
        "reference",
        "current",
        "target",
        "message_id",
        "setpoint",
    ),
    [
        ("00", "00", "04", "00", 20.5, 21.0, 0x4201, 22.0),
        ("00", "00", "01", "01", 33.5, 30.0, 0x4247, 22.0),
        ("01", "00", "04", "00", 33.5, 2.0, 0x4248, 3.0),
        ("00", "01", "01", "01", 33.5, 2.0, 0x4248, 3.0),
        ("00", "00", "00", "00", 33.5, 2.0, 0x4248, 3.0),
    ],
)
async def test_control_source(
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    thermostat1: str,
    thermostat2: str,
    operation: str,
    reference: str,
    current: float,
    target: float,
    message_id: int,
    setpoint: float,
) -> None:
    """Literal precedence cases choose both displayed values and command IDs."""
    for message, payload in [
        (0x4095, thermostat1),
        (0x4096, thermostat2),
        (0x4001, operation),
        (0x406F, reference),
    ]:
        report("200000", message, payload)
    await hass.async_block_till_done()
    climate = entity_id(hass, "climate", "heating")
    state = hass.states.get(climate)
    assert state.attributes["current_temperature"] == current
    assert state.attributes["temperature"] == target
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": climate, "temperature": setpoint},
        blocking=True,
    )
    write = mock_nasa.return_value.devices["200000"].write_attributes_confirmed
    values = write.await_args.args[0]
    assert [(msg.MESSAGE_ID, value) for msg, value in values.items()] == [
        (message_id, setpoint)
    ]
    assert write.await_args.kwargs == VERIFIED_WRITE


@pytest.mark.parametrize("missing", [0x4095, 0x4096, 0x406F])
@pytest.mark.parametrize("null_value", [False, True])
async def test_missing_inputs(
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    missing: int,
    *,
    null_value: bool,
) -> None:
    """Unknown control settings cannot send an unsafe setpoint."""
    device = mock_nasa.return_value.devices["200000"]
    if null_value:
        device.attributes[missing] = MESSAGE_PARSERS[missing](value=None)
    else:
        device.attributes.pop(missing)
    report("200000", 0x4201, "00d2")
    await hass.async_block_till_done()
    climate = entity_id(hass, "climate", "heating")
    assert hass.states.get(climate).attributes["temperature"] is None
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": climate, "temperature": 22.0},
        blocking=True,
    )
    device.write_attributes_confirmed.assert_not_awaited()
    report("200000", missing, "00")
    await hass.async_block_till_done()
    assert hass.states.get(climate).attributes["temperature"] == 21.0


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("heat", InOperationMode.HEAT),
        ("cool", InOperationMode.COOL),
        ("auto", InOperationMode.AUTO),
        ("fan_only", InOperationMode.FAN),
    ],
)
async def test_hvac_mode(
    hass: HomeAssistant, mock_nasa: MagicMock, mode: str, expected: InOperationMode
) -> None:
    """Selecting an HVAC mode sends mode and power on in one NASA request."""
    await hass.services.async_call(
        "climate",
        "set_hvac_mode",
        {"entity_id": entity_id(hass, "climate", "heating"), "hvac_mode": mode},
        blocking=True,
    )
    device = mock_nasa.return_value.devices["200000"]
    device.write_attributes_confirmed.assert_awaited_once()
    call = device.write_attributes_confirmed.await_args
    assert [(msg.MESSAGE_ID, value) for msg, value in call.args[0].items()] == [
        (0x4001, expected),
        (0x4000, InOperationPower.ON_STATE_1),
    ]
    assert call.kwargs == VERIFIED_WRITE


@pytest.mark.parametrize(
    ("action", "value"),
    [
        ("turn_on", InOperationPower.ON_STATE_1),
        ("turn_off", InOperationPower.OFF),
        ("set_hvac_mode", InOperationPower.OFF),
    ],
)
async def test_power(
    hass: HomeAssistant, mock_nasa: MagicMock, action: str, value: InOperationPower
) -> None:
    """Power actions send the NASA operation-power message as a request."""
    data = {"entity_id": entity_id(hass, "climate", "heating")}
    if action == "set_hvac_mode":
        data["hvac_mode"] = "off"
    await hass.services.async_call("climate", action, data, blocking=True)
    device = mock_nasa.return_value.devices["200000"]
    device.write_attributes_confirmed.assert_awaited_once_with(
        {indoor.InOperationPowerMessage: value}, **VERIFIED_WRITE
    )


@pytest.mark.parametrize(
    ("power", "mode", "status", "expected"),
    [
        ("00", "04", "00", "off"),
        ("01", "04", "00", "idle"),
        ("01", "04", "02", "heating"),
        ("01", "01", "02", "cooling"),
        ("01", "04", "01", "preheating"),
        ("01", "04", "05", "defrosting"),
        ("01", "04", "1a", "defrosting"),
    ],
)
async def test_hvac_action(
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    power: str,
    mode: str,
    status: str,
    expected: str,
) -> None:
    """Cross-device parser listeners update the climate's HVAC action."""
    report("200000", 0x4000, power)
    report("200000", 0x4001, mode)

    message = OutdoorOperationStatusMessage.parse_payload(bytes.fromhex(status))
    for callback in list(mock_nasa.return_value.parser._packet_listeners[0x8001]):
        callback(
            messageNumber=0x8001,
            packet=message,
            dest="510000",
            formattedMessageNumber="0x8001",
        )
    await hass.async_block_till_done()
    assert (
        hass.states.get(entity_id(hass, "climate", "heating")).attributes["hvac_action"]
        == expected
    )


@pytest.mark.parametrize(
    ("mode", "valve", "expected"),
    [
        ("04", "00", "heating"),
        ("04", "01", "idle"),
        ("01", "00", "cooling"),
        ("01", "01", "idle"),
    ],
)
async def test_hvac_action_follows_3way_valve(
    *,
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    mode: str,
    valve: str,
    expected: str,
) -> None:
    """While the 3-way valve feeds the DHW tank, the space zone is idle."""
    report("200000", 0x4000, "01")
    report("200000", 0x4001, mode)

    message = OutdoorOperationStatusMessage.parse_payload(bytes.fromhex("02"))
    for callback in list(mock_nasa.return_value.parser._packet_listeners[0x8001]):
        callback(
            messageNumber=0x8001,
            packet=message,
            dest="510000",
            formattedMessageNumber="0x8001",
        )
    report("200000", 0x4067, valve)
    await hass.async_block_till_done()
    assert (
        hass.states.get(entity_id(hass, "climate", "heating")).attributes["hvac_action"]
        == expected
    )


def _outdoor_report(mock_nasa: MagicMock, message_id: int, payload: str) -> None:
    """Deliver an outdoor-unit packet to every parser listener for it."""
    message = MESSAGE_PARSERS[message_id].parse_payload(bytes.fromhex(payload))
    for callback in list(mock_nasa.return_value.parser._packet_listeners[message_id]):
        callback(
            messageNumber=message_id,
            packet=message,
            dest="510000",
            formattedMessageNumber=hex(message_id),
        )


@pytest.mark.parametrize(
    ("power", "mode", "valve", "status", "compressor", "expected"),
    [
        # The compressor decides between heating and idle in normal operation.
        ("01", "04", "00", "02", "01", "heating"),
        ("01", "04", "00", "02", "00", "idle"),
        # Any other running state still heats while the compressor runs.
        ("01", "04", "00", "03", "01", "heating"),
        ("01", "04", "00", "00", "01", "heating"),
        ("01", "01", "00", "04", "01", "cooling"),
        # Water law (auto) mode heats as well.
        ("01", "00", "00", "02", "01", "heating"),
        # Start-up and defrost follow the outdoor unit while the zone is served.
        ("01", "04", "00", "01", "01", "preheating"),
        ("01", "04", "00", "05", "01", "defrosting"),
        # A DHW cycle (valve on the tank) never shows on the zone.
        ("01", "04", "01", "01", "01", "idle"),
        ("01", "04", "01", "05", "01", "idle"),
        ("01", "04", "01", "02", "01", "idle"),
        # A zone that is switched off stays off.
        ("00", "04", "00", "05", "01", "off"),
        ("00", "04", "00", "02", "01", "off"),
    ],
)
async def test_hvac_action_follows_compressor(
    *,
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    power: str,
    mode: str,
    valve: str,
    status: str,
    compressor: str,
    expected: str,
) -> None:
    """The zone heats only while it is served and the compressor runs."""
    report("200000", 0x4000, power)
    report("200000", 0x4001, mode)
    report("200000", 0x4067, valve)
    _outdoor_report(mock_nasa, 0x8001, status)
    _outdoor_report(mock_nasa, 0x8010, compressor)
    await hass.async_block_till_done()
    assert (
        hass.states.get(entity_id(hass, "climate", "heating")).attributes["hvac_action"]
        == expected
    )


async def test_hvac_action_updates_on_compressor_report(
    hass: HomeAssistant, mock_nasa: MagicMock, report: Report
) -> None:
    """A compressor report alone refreshes the climate's action."""
    report("200000", 0x4000, "01")
    report("200000", 0x4001, "04")
    _outdoor_report(mock_nasa, 0x8001, "02")
    _outdoor_report(mock_nasa, 0x8010, "01")
    await hass.async_block_till_done()
    climate = entity_id(hass, "climate", "heating")
    assert hass.states.get(climate).attributes["hvac_action"] == "heating"
    _outdoor_report(mock_nasa, 0x8010, "00")
    await hass.async_block_till_done()
    assert hass.states.get(climate).attributes["hvac_action"] == "idle"


@pytest.mark.parametrize("setting", ["01", "02", "03", "04"])
async def test_remote_controller_does_not_override(
    hass: HomeAssistant, report: Report, setting: str
) -> None:
    """FSV2093 cannot change the room reference selected by the thermostats."""
    report("200000", 0x4127, setting)
    await hass.async_block_till_done()
    state = hass.states.get(entity_id(hass, "climate", "heating"))
    assert state.attributes["current_temperature"] == 20.5
    assert state.attributes["temperature"] == 21.0


@pytest.mark.parametrize(
    ("power", "mode", "expected_state"),
    [
        (None, "04", "unknown"),
        ("01", None, "unknown"),
        ("00", None, "off"),
        ("01", "04", "heat"),
    ],
)
@pytest.mark.parametrize("null_value", [False, True])
async def test_state_unknown_until_read(
    *,
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    power: str | None,
    mode: str | None,
    expected_state: str,
    null_value: bool,
) -> None:
    """A power or mode that has not been read yet is unknown, not "off"."""
    device = mock_nasa.return_value.devices["200000"]
    for message_id, payload in [(0x4000, power), (0x4001, mode)]:
        if payload is not None:
            report("200000", message_id, payload)
        elif null_value:
            report("200000", message_id, None)
        else:
            device.attributes.pop(message_id)
    report("200000", 0x4201, "00d2")
    await hass.async_block_till_done()
    state = hass.states.get(entity_id(hass, "climate", "heating"))
    assert state.state == expected_state
    if expected_state == "unknown":
        assert state.attributes.get("hvac_action") is None


@pytest.mark.parametrize(
    ("mode", "reference", "minimum", "maximum"),
    [
        # Water law (auto) mode sets an offset on the curve, not a temperature.
        ("00", "00", -5.0, 5.0),
        ("04", "00", -5.0, 50.0),
        ("04", "01", -5.0, 50.0),
    ],
)
async def test_temperature_limits(
    *,
    hass: HomeAssistant,
    report: Report,
    mode: str,
    reference: str,
    minimum: float,
    maximum: float,
) -> None:
    """The limits follow what the target temperature currently means."""
    report("200000", 0x4001, mode)
    report("200000", 0x406F, reference)
    await hass.async_block_till_done()
    state = hass.states.get(entity_id(hass, "climate", "heating"))
    assert state.attributes["min_temp"] == minimum
    assert state.attributes["max_temp"] == maximum


async def test_water_law_offset_out_of_range(
    hass: HomeAssistant, mock_nasa: MagicMock, report: Report
) -> None:
    """An offset the unit cannot apply is rejected instead of sent."""
    report("200000", 0x4001, "00")
    await hass.async_block_till_done()
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "climate",
            "set_temperature",
            {"entity_id": entity_id(hass, "climate", "heating"), "temperature": 22.0},
            blocking=True,
        )
    device = mock_nasa.return_value.devices["200000"]
    device.write_attributes_confirmed.assert_not_awaited()
