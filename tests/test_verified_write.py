"""Control writes are confirmed by the library; failures reach the caller."""

import asyncio
from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pysamsungnasa.device import TransactionResult
from pysamsungnasa.protocol.enum import InOperationMode, InOperationPower
from pysamsungnasa.protocol.factory.messages.indoor import (
    DhwTargetTemperature,
    InOperationModeMessage,
    InOperationPowerMessage,
)

from custom_components.samsungehs.helpers import async_write_verified

from . import VERIFIED_WRITE, entity_id


def fake_device(outcome: str, *, verified: bool | None = None) -> MagicMock:
    """Fake a device whose confirmed write ends the given way."""
    device = MagicMock()
    device.write_attributes_confirmed = AsyncMock(
        return_value=TransactionResult(outcome=outcome, verified=verified)
    )
    return device


@pytest.mark.parametrize(
    ("outcome", "verified"),
    [("ack", True), ("abandoned", True), ("superseded", None)],
)
async def test_confirmed_or_replaced_write_is_silent(
    caplog: pytest.LogCaptureFixture, outcome: str, *, verified: bool | None
) -> None:
    """A confirmed write, or one a newer command replaced, needs no report."""
    device = fake_device(outcome, verified=verified)
    values = {DhwTargetTemperature: 50.0}
    await async_write_verified(device, values)
    device.write_attributes_confirmed.assert_awaited_once_with(values, **VERIFIED_WRITE)
    assert not caplog.records


@pytest.mark.parametrize(
    ("outcome", "verified", "error"),
    [
        ("ack", False, "did not apply"),
        ("abandoned", False, "did not apply"),
        ("nack", None, "rejected"),
        ("failed", None, "could not be sent"),
    ],
)
async def test_failed_write_raises(
    outcome: str, error: str, *, verified: bool | None
) -> None:
    """A write known not to have worked fails the service call."""
    with pytest.raises(HomeAssistantError, match=error):
        await async_write_verified(
            fake_device(outcome, verified=verified), {DhwTargetTemperature: 50.0}
        )


@pytest.mark.parametrize("outcome", ["ack", "abandoned", "timeout", "unconfirmed"])
async def test_unconfirmed_write_only_warns(
    caplog: pytest.LogCaptureFixture, outcome: str
) -> None:
    """Without a read-back the result is unknown, which is not a failure."""
    await async_write_verified(fake_device(outcome), {DhwTargetTemperature: 50.0})
    assert "could not be confirmed" in caplog.text
    assert "DhwTargetTemperature" in caplog.text


@pytest.fixture
def wire(mock_nasa: MagicMock) -> Generator[dict]:
    """Run the library's real confirmed write against a faked bus."""
    nasa = mock_nasa.return_value
    device = nasa.devices["200000"]
    del device.write_attributes_confirmed  # back to the library's own method
    unit = {
        "applies": True,
        "sends": 0,
        "values": {
            InOperationModeMessage: InOperationMode.AUTO,
            InOperationPowerMessage: InOperationPower.OFF,
        },
        "wanted": {
            InOperationModeMessage: InOperationMode.COOL,
            InOperationPowerMessage: InOperationPower.ON_STATE_1,
        },
    }

    async def send_command(_message: list[str]) -> int:
        unit["sends"] += 1
        if unit["applies"]:
            unit["values"].update(unit["wanted"])
        asyncio.get_running_loop().call_soon(
            nasa.client._clear_pending_write, "200000", [], unit["sends"], "ack"
        )
        return unit["sends"]

    nasa.client.send_command = send_command
    device.get_attribute = AsyncMock(
        side_effect=lambda message, **_: message(value=unit["values"][message])
    )
    with patch("custom_components.samsungehs.helpers.WRITE_VERIFY_DELAY", 0):
        yield unit


async def set_cool(hass: HomeAssistant) -> None:
    """Ask the climate entity for cooling: mode and power in one packet."""
    await hass.services.async_call(
        "climate",
        "set_hvac_mode",
        {"entity_id": entity_id(hass, "climate", "heating"), "hvac_mode": "cool"},
        blocking=True,
    )


@pytest.mark.usefixtures("indoor_reports")
@pytest.mark.platforms("climate")
async def test_applied_command_is_sent_once(hass: HomeAssistant, wire: dict) -> None:
    """A command the unit applies is confirmed without a resend."""
    await set_cool(hass)
    assert wire["sends"] == 1


@pytest.mark.usefixtures("indoor_reports")
@pytest.mark.platforms("climate")
async def test_ignored_command_is_resent_and_reported(
    hass: HomeAssistant, wire: dict
) -> None:
    """A command the unit ignores is sent again, then reported as failed."""
    wire["applies"] = False
    with pytest.raises(HomeAssistantError):
        await set_cool(hass)
    assert wire["sends"] == 2
