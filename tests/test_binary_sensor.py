"""Binary sensors update from parsed library reports."""

from unittest.mock import MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import async_get_platforms
from pysamsungnasa.protocol.factory.messages import MESSAGE_PARSERS
from pytest_homeassistant.common import MockConfigEntry

from . import DOMAIN, Report, entity_id

pytestmark = pytest.mark.platforms("binary_sensor")


@pytest.mark.usefixtures("integration")
@pytest.mark.parametrize(
    ("address", "key", "message_id", "payload", "expected"),
    [
        ("100000", "defrost", 0x8001, "05", "on"),
        ("100000", "defrost", 0x8001, "1a", "on"),
        ("100000", "defrost", 0x8001, "02", "off"),
        ("100000", "defrost", 0x8001, "00", "off"),
        ("100000", "defrost", 0x8001, "01", "off"),
        ("100000", "four_way_valve", 0x801A, "01", "on"),
        ("100000", "four_way_valve", 0x801A, "00", "off"),
        ("200000", "indoor_thermo_on", 0x4028, "01", "on"),
        ("200000", "indoor_thermo_on", 0x4028, "00", "off"),
        ("200000", "indoor_dhw_on", 0x408B, "01", "on"),
        ("200000", "indoor_dhw_on", 0x408B, "00", "off"),
        ("200000", "indoor_booster_heater_on", 0x4087, "01", "on"),
        ("200000", "indoor_booster_heater_on", 0x4087, "00", "off"),
    ],
)
async def test_states(
    hass: HomeAssistant,
    report: Report,
    address: str,
    key: str,
    message_id: int,
    payload: str,
    expected: str,
) -> None:
    """Defrost, valves and thermo-on retain their message mappings."""
    report(address, message_id, payload)
    await hass.async_block_till_done()
    assert (
        hass.states.get(entity_id(hass, "binary_sensor", key, address)).state
        == expected
    )


async def test_poll_dependencies(integration: MockConfigEntry) -> None:
    """DHW operating and booster heater changes are not announced, so poll them."""
    assert {0x408B, 0x4087} <= set(
        integration.runtime_data.coordinator.messages_to_read["200000"]
    )


def _compressor_report(mock_nasa: MagicMock, payload: str) -> None:
    """Deliver an outdoor compressor packet to every parser listener for it."""
    message = MESSAGE_PARSERS[0x8010].parse_payload(bytes.fromhex(payload))
    for callback in list(mock_nasa.return_value.parser._packet_listeners[0x8010]):
        callback(
            messageNumber=0x8010,
            packet=message,
            dest="510000",
            formattedMessageNumber="0x8010",
        )


@pytest.mark.usefixtures("integration")
@pytest.mark.parametrize(
    ("power", "valve", "compressor", "expected"),
    [
        ("01", "01", "01", "on"),
        # Valve on the tank but the compressor not (yet) running.
        ("01", "01", "00", "off"),
        # Compressor running for the space heating zone.
        ("01", "00", "01", "off"),
        # DHW switched off.
        ("00", "01", "01", "off"),
        # Not known until everything that can turn it on has been read.
        ("01", "01", None, "unknown"),
        (None, "01", "01", "unknown"),
        ("01", None, "01", "unknown"),
        # Known to be off as soon as DHW power or the valve says so.
        ("00", None, None, "off"),
        (None, "00", None, "off"),
    ],
)
async def test_dhw_heating(
    *,
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    power: str | None,
    valve: str | None,
    compressor: str | None,
    expected: str,
) -> None:
    """Hot water heating needs DHW power, the valve on the tank and the compressor."""
    for message_id, payload in [(0x4065, power), (0x4067, valve)]:
        if payload is not None:
            report("200000", message_id, payload)
    if compressor is not None:
        _compressor_report(mock_nasa, compressor)
    report("200000", 0x4028, "01")
    await hass.async_block_till_done()
    assert (
        hass.states.get(entity_id(hass, "binary_sensor", "dhw_heating")).state
        == expected
    )


@pytest.mark.usefixtures("integration")
async def test_dhw_heating_updates_on_compressor_report(
    hass: HomeAssistant, mock_nasa: MagicMock, report: Report
) -> None:
    """A compressor report alone refreshes hot water heating."""
    report("200000", 0x4065, "01")
    report("200000", 0x4067, "01")
    _compressor_report(mock_nasa, "00")
    await hass.async_block_till_done()
    sensor = entity_id(hass, "binary_sensor", "dhw_heating")
    assert hass.states.get(sensor).state == "off"
    _compressor_report(mock_nasa, "01")
    await hass.async_block_till_done()
    assert hass.states.get(sensor).state == "on"
    assert hass.states.get(sensor).name == "200000 Hot water heating"


@pytest.mark.usefixtures("integration")
async def test_dhw_heating_unknown_while_disconnected(
    hass: HomeAssistant, mock_nasa: MagicMock, report: Report
) -> None:
    """A lost connection discards the last reports rather than reusing them."""
    report("200000", 0x4065, "01")
    report("200000", 0x4067, "01")
    _compressor_report(mock_nasa, "01")
    await hass.async_block_till_done()
    sensor = entity_id(hass, "binary_sensor", "dhw_heating")
    (platform,) = async_get_platforms(hass, DOMAIN)
    entity = platform.entities[sensor]
    assert entity.is_on is True

    mock_nasa.return_value.client._is_connected = False

    # Home Assistant does not ask unavailable entities for a state.
    assert entity.is_on is None
