"""Entities that use the settings coordinator."""

from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pysamsungnasa.protocol.factory.messages.indoor import (
    InFsv3083,
    InFsv5021,
    InFsv5051,
    InOutingModeMessage,
    InRoomTempSensorMessage,
    InRoomTempSensorZone2Message,
    InSilenceMessage,
)
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.samsungehs.select import SELECTS
from custom_components.samsungehs.switch import SWITCHES

from . import Report, entity_id

OUTING = InOutingModeMessage.MESSAGE_ID
# A switch for a setting that is polled
RATIO = InFsv5051.MESSAGE_ID
QUIET = InSilenceMessage.MESSAGE_ID
FLAGS = {
    InRoomTempSensorMessage.MESSAGE_ID,
    InRoomTempSensorZone2Message.MESSAGE_ID,
}


def read_ids(read: AsyncMock) -> list[int]:
    """Return every message ID requested from the bus."""
    return [message_id for args in read.await_args_list for message_id in args.args[0]]


async def advance(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta
) -> None:
    """Move time forward and let scheduled work run."""
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_poll_lists(integration: MockConfigEntry) -> None:
    """Settings are polled slowly; quiet mode stays live."""
    live = integration.runtime_data.coordinator.messages_to_read["200000"]
    settings = integration.runtime_data.settings_coordinator.messages_to_read["200000"]
    expected = {RATIO, InFsv3083.MESSAGE_ID, InFsv5021.MESSAGE_ID, *FLAGS}
    assert expected <= set(settings)
    assert not expected & set(live)
    assert QUIET in live
    assert QUIET not in settings
    assert len(settings) == len(set(settings))
    assert not set(live) & set(settings)


async def test_every_select_and_switch_setting_is_polled(
    integration: MockConfigEntry,
) -> None:
    """A change made at the wired controller must show up without a restart."""
    runtime = integration.runtime_data
    polled = set(runtime.coordinator.messages_to_read["200000"]) | set(
        runtime.settings_coordinator.messages_to_read["200000"]
    )
    missing = [
        description.key
        for description in (*SELECTS, *SWITCHES)
        if description.message.MESSAGE_ID not in polled
    ]
    assert not missing


async def test_live_registration_wins(integration: MockConfigEntry) -> None:
    """A message wanted by both coordinators is only polled live."""
    runtime = integration.runtime_data
    live, slow = runtime.coordinator, runtime.settings_coordinator
    runtime.register_poll(slow, "200000", 1)
    runtime.register_poll(live, "200000", 1)
    runtime.register_poll(slow, "200000", 1)
    assert live.messages_to_read["200000"].count(1) == 1
    assert 1 not in slow.messages_to_read["200000"]


async def test_report_does_not_poll_settings(
    hass: HomeAssistant,
    integration: MockConfigEntry,
    mock_nasa: MagicMock,
    report: Report,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A packet from the device updates a setting without re-reading them all."""
    # Arm the schedule on the frozen clock
    await integration.runtime_data.settings_coordinator.async_refresh()
    await advance(hass, freezer, timedelta(seconds=11))
    read = mock_nasa.return_value.client.nasa_read
    read.reset_mock()
    report("200000", RATIO, "01")
    await hass.async_block_till_done()
    await advance(hass, freezer, timedelta(seconds=11))
    target = entity_id(hass, "switch", "frequency_ratio_control")
    assert hass.states.get(target).state == "on"
    assert RATIO not in read_ids(read)
    await advance(hass, freezer, timedelta(minutes=15))
    assert read_ids(read).count(RATIO) == 1


async def test_settings_follow_live_availability(
    hass: HomeAssistant,
    integration: MockConfigEntry,
    mock_nasa: MagicMock,
    report: Report,
) -> None:
    """Settings go unavailable and recover with the live coordinator."""
    report("200000", RATIO, "01")
    await hass.async_block_till_done()
    target = entity_id(hass, "switch", "frequency_ratio_control")
    coordinator = integration.runtime_data.coordinator
    read = mock_nasa.return_value.client.nasa_read
    read.side_effect = TimeoutError
    await coordinator.async_refresh()
    assert hass.states.get(target).state == "unavailable"
    read.side_effect = None
    await coordinator.async_refresh()
    assert hass.states.get(target).state == "on"
    mock_nasa.return_value.client._is_connected = False
    await coordinator.async_refresh()
    assert hass.states.get(target).state == "unavailable"


async def test_failed_settings_read_keeps_entities(
    hass: HomeAssistant,
    integration: MockConfigEntry,
    mock_nasa: MagicMock,
    report: Report,
) -> None:
    """One lost slow read does not hide settings for 15 minutes."""
    report("200000", RATIO, "01")
    await hass.async_block_till_done()
    mock_nasa.return_value.client.nasa_read.side_effect = TimeoutError
    await integration.runtime_data.settings_coordinator.async_refresh()
    await hass.async_block_till_done()
    assert not integration.runtime_data.settings_coordinator.last_update_success
    assert (
        hass.states.get(entity_id(hass, "switch", "frequency_ratio_control")).state
        == "on"
    )


@pytest.mark.platforms("sensor")
async def test_room_sensor_flags_without_their_entities(
    hass: HomeAssistant,
    integration: MockConfigEntry,
    mock_nasa: MagicMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Room sensors still learn whether they are fitted."""
    runtime = integration.runtime_data
    read = mock_nasa.return_value.client.nasa_read
    runtime.coordinator._first_refresh = True
    read.reset_mock()
    await runtime.coordinator.async_refresh()
    assert set(read_ids(read)) >= FLAGS
    await runtime.settings_coordinator.async_refresh()
    await advance(hass, freezer, timedelta(seconds=11))
    read.reset_mock()
    await advance(hass, freezer, timedelta(minutes=16))
    assert set(read_ids(read)) >= FLAGS


async def test_update_entity_reads_settings(
    hass: HomeAssistant, integration: MockConfigEntry, mock_nasa: MagicMock
) -> None:
    """The built-in action reads settings without waiting for the schedule."""
    assert await async_setup_component(hass, "homeassistant", {})
    read = mock_nasa.return_value.client.nasa_read
    read.reset_mock()
    await hass.services.async_call(
        "homeassistant",
        "update_entity",
        {"entity_id": entity_id(hass, "switch", "frequency_ratio_control")},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert RATIO in read_ids(read)


@pytest.mark.parametrize(
    ("domain", "key", "action", "data", "message_id"),
    [
        ("number", "fsv3083_bsh_capacity", "set_value", {"value": 3}, 0x42EF),
        (
            "select",
            "use_thermostat_zone_1",
            "select_option",
            {"option": "thermostat_only"},
            0x4095,
        ),
        ("switch", "outing_mode", "turn_on", {}, 0x406D),
        ("switch", "outing_mode", "turn_off", {}, 0x406D),
    ],
)
async def test_write_reads_back(
    hass: HomeAssistant,
    integration: MockConfigEntry,
    mock_nasa: MagicMock,
    domain: str,
    key: str,
    action: str,
    data: dict,
    message_id: int,
) -> None:
    """A setting written from Home Assistant is read back at once."""
    read = mock_nasa.return_value.client.nasa_read
    read.reset_mock()
    await hass.services.async_call(
        domain,
        action,
        {"entity_id": entity_id(hass, domain, key), **data},
        blocking=True,
    )
    assert read.await_args_list == [call([message_id], "200000")]


async def test_live_write_is_not_read_back(
    hass: HomeAssistant, integration: MockConfigEntry, mock_nasa: MagicMock
) -> None:
    """Quiet mode is already polled live."""
    read = mock_nasa.return_value.client.nasa_read
    read.reset_mock()
    await hass.services.async_call(
        "switch",
        "turn_on",
        {"entity_id": entity_id(hass, "switch", "quiet_mode")},
        blocking=True,
    )
    read.assert_not_awaited()
