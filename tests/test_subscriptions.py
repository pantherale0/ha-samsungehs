"""Entities update only for the messages they use."""

from collections import Counter
from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import Entity
from pysamsungnasa.helpers import hex2bin
from pytest_homeassistant.common import MockConfigEntry

from . import Report, entity_id


@pytest.fixture
def writes() -> Iterator[Counter[str]]:
    """Count state writes per entity ID."""
    counter: Counter[str] = Counter()
    original = Entity.async_write_ha_state

    def count(self: Entity) -> None:
        counter[self.entity_id] += 1
        original(self)

    with patch.object(Entity, "async_write_ha_state", count):
        yield counter


async def bus_packet(
    mock_nasa: MagicMock, source: str, message_id: int, payload: str
) -> None:
    """Deliver a one-message packet from source through the real parser."""
    packet = source + "510000" + "80" + "15" + "01" + "01" + f"{message_id:04x}"
    await mock_nasa.return_value.parser.parse_packet(hex2bin(packet + payload))


@pytest.mark.usefixtures("integration")
async def test_report_writes_only_entities_using_it(
    hass: HomeAssistant, report: Report, writes: Counter[str]
) -> None:
    """A DHW temperature report updates the DHW entities, not unrelated ones."""
    report("200000", 0x4237, "0176")
    await hass.async_block_till_done()

    assert writes[entity_id(hass, "sensor", "dhw_tank_temperature")] == 1
    assert writes[entity_id(hass, "water_heater", "dhw")] == 1
    assert writes[entity_id(hass, "climate", "heating")] == 0
    assert writes[entity_id(hass, "sensor", "flow_rate")] == 0


@pytest.mark.usefixtures("integration")
async def test_outdoor_report_updates_indoor_climate_once(
    hass: HomeAssistant, mock_nasa: MagicMock, writes: Counter[str]
) -> None:
    """An outdoor compressor packet reaches the indoor climate exactly once."""
    await bus_packet(mock_nasa, "100000", 0x8010, "01")
    await hass.async_block_till_done()

    indoor = mock_nasa.return_value.devices["200000"]
    assert 0x8010 in indoor.attributes
    assert writes[entity_id(hass, "climate", "heating")] == 1


@pytest.mark.usefixtures("integration")
async def test_indoor_energy_updates_outdoor_cop(
    hass: HomeAssistant, mock_nasa: MagicMock, report: Report
) -> None:
    """The outdoor COP uses the indoor unit's generated energy."""
    cop = entity_id(hass, "sensor", "outdoor_cop", "100000")
    report("100000", 0x8414, "00000064")
    await hass.async_block_till_done()
    assert hass.states.get(cop).state == "unknown"

    await bus_packet(mock_nasa, "200000", 0x4427, "000000c8")
    await hass.async_block_till_done()

    assert hass.states.get(cop).state != "unknown"


@pytest.mark.usefixtures("integration")
async def test_available_attributes_follows_every_message(
    hass: HomeAssistant, report: Report, writes: Counter[str]
) -> None:
    """The available attributes sensor lists every message, so it hears them all."""
    report("200000", 0x4237, "0176")
    await hass.async_block_till_done()

    assert writes[entity_id(hass, "sensor", "available_attributes")] == 1


async def test_unload_removes_every_subscription(
    hass: HomeAssistant, integration: MockConfigEntry, mock_nasa: MagicMock
) -> None:
    """After unload no device, message or cross-device subscription is left."""
    client = mock_nasa.return_value
    assert any(device._packet_callbacks for device in client.devices.values())

    assert await hass.config_entries.async_unload(integration.entry_id)

    for device in client.devices.values():
        assert not device._device_callbacks
        assert not any(device._packet_callbacks.values())
    assert not any(client.parser._packet_listeners.values())


@pytest.mark.usefixtures("integration")
async def test_report_does_not_request_refresh(
    hass: HomeAssistant, integration: MockConfigEntry, report: Report
) -> None:
    """A device report updates entity state without forcing a coordinator poll."""
    coordinator = integration.runtime_data.coordinator
    with patch.object(
        coordinator, "async_request_refresh", wraps=coordinator.async_request_refresh
    ) as request_refresh:
        report("200000", 0x4237, "0176")
        report("200000", 0x4237, "0177")
        await hass.async_block_till_done()
    request_refresh.assert_not_called()
    assert (
        hass.states.get(entity_id(hass, "sensor", "dhw_tank_temperature")).state
        == "37.5"
    )


@pytest.mark.usefixtures("integration")
async def test_own_report_is_not_copied_back(
    hass: HomeAssistant, mock_nasa: MagicMock, writes: Counter[str]
) -> None:
    """A device that reports a message it also copies from others handles it once."""
    await bus_packet(mock_nasa, "100000", 0x4427, "000000c8")
    await hass.async_block_till_done()

    assert writes[entity_id(hass, "sensor", "energy_generation", "100000")] == 1
