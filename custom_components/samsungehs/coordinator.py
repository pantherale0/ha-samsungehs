"""DataUpdateCoordinator for samsungehs."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

if TYPE_CHECKING:
    from .data import SamsungEhsConfigEntry


class SamsungEhsDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from Samsung NASA."""

    config_entry: SamsungEhsConfigEntry
    _first_refresh: bool = True

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize."""
        super().__init__(*args, **kwargs)
        # Messages this coordinator polls, per device address
        self.messages_to_read: dict[str, list[int]] = {}

    async def _async_read(self, messages: dict[str, list[int]]) -> None:
        """Read messages per device."""
        for device_address, message_ids in messages.items():
            # Messages can only be read in batches of 10
            for i in range(0, len(message_ids), 10):
                await self.config_entry.runtime_data.client.client.nasa_read(
                    message_ids[i : i + 10], device_address
                )

    async def _async_update_data(self) -> Any:
        """Update data via library."""
        if not self.config_entry.runtime_data.client.client.is_connected:
            # Attempt to reconnect
            await self.config_entry.runtime_data.client.start()
        if self._first_refresh:
            # Add all messages that need to be read on first run
            await self._async_read(self.config_entry.runtime_data.first_run_messages)
            self._first_refresh = False

        await self._async_read(self.messages_to_read)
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


class SamsungEhsSettingsCoordinator(SamsungEhsDataUpdateCoordinator):
    """Poll values that rarely change, on a slower schedule."""

    async def _async_update_data(self) -> Any:
        """Read the settings, leaving the connection to the live coordinator."""
        if self.config_entry.runtime_data.client.client.is_connected:
            await self._async_read(self.messages_to_read)
        return True
