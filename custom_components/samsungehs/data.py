"""Custom types for samsungehs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry

if TYPE_CHECKING:
    from pysamsungnasa import SamsungNasa

    from .coordinator import (
        SamsungEhsDataUpdateCoordinator,
        SamsungEhsSettingsCoordinator,
    )


@dataclass
class SamsungEhsData:
    """Data for the Samsung EHS integration."""

    client: SamsungNasa
    coordinator: SamsungEhsDataUpdateCoordinator
    settings_coordinator: SamsungEhsSettingsCoordinator
    first_run_messages: dict[str, list[int]] = field(default_factory=dict)

    def coordinator_for(self, description: Any) -> SamsungEhsDataUpdateCoordinator:
        """Return the coordinator an entity description asks for."""
        if description.use_settings_coordinator:
            return self.settings_coordinator
        return self.coordinator

    def register_poll(
        self,
        coordinator: SamsungEhsDataUpdateCoordinator,
        address: str,
        message_id: int,
    ) -> None:
        """Poll a message once, on the live coordinator if anything needs it live."""
        live = self.coordinator.messages_to_read.setdefault(address, [])
        settings = self.settings_coordinator.messages_to_read.setdefault(address, [])
        if message_id in live:
            return
        if coordinator is self.coordinator:
            if message_id in settings:
                settings.remove(message_id)
            live.append(message_id)
        elif message_id not in settings:
            settings.append(message_id)

    def register_first_run_message(self, address: str, message_id: int) -> None:
        """Read a message once when the live coordinator first refreshes."""
        messages = self.first_run_messages.setdefault(address, [])
        if message_id not in messages:
            messages.append(message_id)


type SamsungEhsConfigEntry = ConfigEntry[SamsungEhsData]
