"""Custom types for samsungehs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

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


type SamsungEhsConfigEntry = ConfigEntry[SamsungEhsData]
