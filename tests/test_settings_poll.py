"""Settings are polled on their own, slower interval."""

from datetime import timedelta
from unittest.mock import MagicMock, call

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry

from custom_components.samsungehs.const import (
    CONF_SETTINGS_POLL_INTERVAL,
    DEFAULT_SETTINGS_POLL_INTERVAL,
)
from custom_components.samsungehs.data import SamsungEhsData
from custom_components.samsungehs.entity import register_poll

from . import Report, entity_id


def test_register_poll() -> None:
    """Each message is polled once, and live polling wins over settings."""
    data = SamsungEhsData(client=MagicMock(), coordinator=MagicMock())
    register_poll(data, "200000", 1, setting=True)
    register_poll(data, "200000", 1, setting=True)
    register_poll(data, "200000", 2)
    register_poll(data, "200000", 2)
    register_poll(data, "200000", 2, setting=True)
    assert data.settings_to_read == {"200000": [1]}
    assert data.messages_to_read == {"200000": [2]}
    register_poll(data, "200000", 1)
    assert data.settings_to_read == {"200000": []}
    assert data.messages_to_read == {"200000": [2, 1]}


@pytest.mark.platforms("binary_sensor", "number", "select", "sensor", "switch")
async def test_entities_register_settings(integration: MockConfigEntry) -> None:
    """Number, select and switch values and fitted-sensor flags are settings."""
    runtime = integration.runtime_data
    settings = runtime.settings_to_read["200000"]
    live = runtime.messages_to_read["200000"]
    # FSV 2022 (number), DHW reference (select), frequency ratio control
    # (switch), zone 1 room sensor fitted (binary sensor and sensor),
    # FSV 5021 (sensor).
    for message_id in (0x4257, 0x406F, 0x40A7, 0x4076, 0x427C):
        assert message_id in settings
        assert message_id not in live
    # Zone 1 remote room temperature and quiet mode (timetable) stay live.
    for message_id in (0x423A, 0x4046):
        assert message_id in live
        assert message_id not in settings
    for messages in (settings, live):
        assert len(messages) == len(set(messages))
    assert 0x8010 in runtime.messages_to_read["100000"]


@pytest.mark.platforms("sensor")
async def test_settings_interval(
    integration: MockConfigEntry,
    mock_nasa: MagicMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Settings are read on the first refresh, then once per interval."""
    runtime = integration.runtime_data
    coordinator = runtime.coordinator
    assert coordinator.settings_poll_interval == timedelta(
        minutes=DEFAULT_SETTINGS_POLL_INTERVAL
    )
    runtime.first_run_messages = {}
    runtime.messages_to_read = {"200000": [1]}
    runtime.settings_to_read = {"200000": [2, 3]}
    coordinator._settings_read_at = None
    read = mock_nasa.return_value.client.nasa_read
    read.reset_mock()
    await coordinator.async_refresh()
    assert read.await_args_list == [call([1], "200000"), call([2, 3], "200000")]
    read.reset_mock()
    freezer.tick(timedelta(minutes=DEFAULT_SETTINGS_POLL_INTERVAL - 1))
    await coordinator.async_refresh()
    assert read.await_args_list == [call([1], "200000")]
    read.reset_mock()
    freezer.tick(timedelta(minutes=1))
    await coordinator.async_refresh()
    assert read.await_args_list == [call([1], "200000"), call([2, 3], "200000")]


@pytest.mark.platforms("sensor")
async def test_options_flow(hass: HomeAssistant, integration: MockConfigEntry) -> None:
    """The settings interval is an option and takes effect after the reload."""
    result = await hass.config_entries.options.async_init(integration.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SETTINGS_POLL_INTERVAL: 60}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert integration.options == {CONF_SETTINGS_POLL_INTERVAL: 60}
    assert integration.runtime_data.coordinator.settings_poll_interval == timedelta(
        minutes=60
    )


@pytest.mark.platforms("button")
async def test_refresh_settings_button(
    hass: HomeAssistant, integration: MockConfigEntry, mock_nasa: MagicMock
) -> None:
    """The indoor unit's button reads that unit's settings at once."""
    runtime = integration.runtime_data
    runtime.settings_to_read = {
        "200000": list(range(11)),
        "100000": [99],
    }
    read = mock_nasa.return_value.client.nasa_read
    read.reset_mock()
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": entity_id(hass, "button", "refresh_settings")},
        blocking=True,
    )
    assert read.await_args_list == [
        call(list(range(10)), "200000"),
        call([10], "200000"),
    ]
    assert hass.states.get(entity_id(hass, "button", "refresh_settings")).name == (
        "200000 Refresh settings"
    )


@pytest.mark.usefixtures("integration")
@pytest.mark.platforms("number", "select", "switch")
@pytest.mark.parametrize(
    ("domain", "key", "message_id", "payload", "service", "data"),
    [
        (
            "number",
            "fsv2012_outdoor_temp_heating_min",
            0x4255,
            "0096",
            "set_value",
            {"value": 16.0},
        ),
        (
            "select",
            "temperature_reference",
            0x406F,
            "00",
            "select_option",
            {"option": "water_out"},
        ),
        ("switch", "quiet_mode", 0x4046, "00", "turn_on", {}),
        ("switch", "quiet_mode", 0x4046, "01", "turn_off", {}),
    ],
)
async def test_setting_read_back_after_write(
    *,
    hass: HomeAssistant,
    mock_nasa: MagicMock,
    report: Report,
    domain: str,
    key: str,
    message_id: int,
    payload: str,
    service: str,
    data: dict,
) -> None:
    """A setting written from HA is read back at once, not on the next poll."""
    report("200000", message_id, payload)
    await hass.async_block_till_done()
    read = mock_nasa.return_value.client.nasa_read
    read.reset_mock()
    await hass.services.async_call(
        domain,
        service,
        {"entity_id": entity_id(hass, domain, key), **data},
        blocking=True,
    )
    mock_nasa.return_value.devices["200000"].write_attribute.assert_awaited_once()
    assert read.await_args_list == [call([message_id], "200000")]
