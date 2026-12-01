"""DataUpdateCoordinator for samsungehs."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import DEFAULT_SETTINGS_POLL_INTERVAL

if TYPE_CHECKING:
    from .data import SamsungEhsConfigEntry


class SamsungEhsDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from Samsung NASA."""

    config_entry: SamsungEhsConfigEntry
    _first_refresh: bool = True
    settings_poll_interval: timedelta = timedelta(
        minutes=DEFAULT_SETTINGS_POLL_INTERVAL
    )
    _settings_read_at: datetime | None = None

    async def _async_read(self, messages: dict[str, list[int]]) -> None:
        """Read messages per device in batches of 10 (the NASA limit)."""
        for device_address, message_ids in messages.items():
            for i in range(0, len(message_ids), 10):
                await self.config_entry.runtime_data.client.client.nasa_read(
                    message_ids[i : i + 10], device_address
                )

    async def async_read_settings(self, device_address: str | None = None) -> None:
        """Read settings now, for one device or (by default) all of them."""
        settings = self.config_entry.runtime_data.settings_to_read
        if device_address is None:
            await self._async_read(settings)
            self._settings_read_at = dt_util.utcnow()
            return
        await self._async_read({device_address: settings.get(device_address, [])})

    async def _async_update_data(self) -> Any:
        """Update data via library."""
        if not self.config_entry.runtime_data.client.client.is_connected:
            # Attempt to reconnect
            await self.config_entry.runtime_data.client.start()
        if self._first_refresh:
            # Add all messages that need to be read on first run
            await self._async_read(self.config_entry.runtime_data.first_run_messages)
            self._first_refresh = False

        await self._async_read(self.config_entry.runtime_data.messages_to_read)
        if (
            self._settings_read_at is None
            or dt_util.utcnow() - self._settings_read_at >= self.settings_poll_interval
        ):
            await self.async_read_settings()

        return True

    async def write_message(
        self, device_address: str, request_type: Any, message: Any
    ) -> None:
        """Write a message to the device."""
        await self.config_entry.runtime_data.client.send_message(
            device_address,
            request_type=request_type,
            messages=[message],
        )
