"""Manage entities whose existence follows a device feature setting."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_registry import RegistryEntryDisabler

from .const import DOMAIN

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from homeassistant.config_entries import ConfigSubentry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity import Entity
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
    from pysamsungnasa.device import NasaDevice
    from pysamsungnasa.protocol.factory.types import BaseMessage

    from .data import SamsungEhsConfigEntry


class FeatureEntityLifecycle:
    """Add, disable, and restore entities as a feature changes state."""

    def __init__(  # noqa: PLR0913 - the lifecycle dependencies stay explicit
        self,
        hass: HomeAssistant,
        entry: SamsungEhsConfigEntry,
        subentry: ConfigSubentry,
        entity_domain: str,
        message: type[BaseMessage],
        entities: Mapping[str, Callable[[], Entity]],
        is_enabled: Callable[[NasaDevice], bool | None],
        async_add_entities: AddConfigEntryEntitiesCallback,
    ) -> None:
        """Initialize and subscribe to feature-setting updates."""
        self._entry = entry
        assert subentry.unique_id is not None  # noqa: S101
        assert message.MESSAGE_ID is not None  # noqa: S101
        self._address = subentry.unique_id
        self._subentry_id = subentry.subentry_id
        self._entity_domain = entity_domain
        self._entities = entities
        self._is_enabled = is_enabled
        self._async_add_entities = async_add_entities
        self._added: set[str] = set()
        self._device = entry.runtime_data.client.devices[self._address]
        self._registry = er.async_get(hass)

        data = entry.runtime_data
        data.register_poll(data.settings_coordinator, self._address, message.MESSAGE_ID)
        data.register_first_run_message(self._address, message.MESSAGE_ID)
        self._device_callback = self._handle_device_update
        self._device.add_device_callback(self._device_callback)
        self._remove_settings_listener = data.settings_coordinator.async_add_listener(
            self._handle_settings_update
        )
        entry.async_on_unload(self.async_unload)
        self._update_entities()

    @callback
    def _handle_device_update(self, _device: NasaDevice) -> None:
        """Reconcile entities when a NASA message arrives."""
        self._update_entities()

    @callback
    def _handle_settings_update(self) -> None:
        """Reconcile entities after the settings coordinator polls."""
        self._update_entities()

    def _update_entities(self) -> None:
        """Apply explicit support changes without overriding user choices."""
        enabled = self._is_enabled(self._device)
        to_add: list[Entity] = []

        for unique_id, create_entity in self._entities.items():
            entity_id = self._registry.async_get_entity_id(
                self._entity_domain, DOMAIN, unique_id
            )
            registry_entry = (
                self._registry.async_get(entity_id) if entity_id is not None else None
            )

            if enabled is False:
                if registry_entry is not None and registry_entry.disabled_by is None:
                    self._registry.async_update_entity(
                        registry_entry.entity_id,
                        disabled_by=RegistryEntryDisabler.INTEGRATION,
                    )
                self._added.discard(unique_id)
                continue

            if registry_entry is not None and registry_entry.disabled_by is not None:
                if (
                    enabled is True
                    and registry_entry.disabled_by is RegistryEntryDisabler.INTEGRATION
                    and not self._entry.pref_disable_new_entities
                ):
                    self._registry.async_update_entity(
                        registry_entry.entity_id, disabled_by=None
                    )
                    to_add.append(create_entity())
                    self._added.add(unique_id)
                else:
                    self._added.discard(unique_id)
                continue

            if unique_id not in self._added:
                # Unknown is conservative: keep existing entities and create new
                # ones unless the feature is explicitly reported as disabled.
                to_add.append(create_entity())
                self._added.add(unique_id)

        if to_add:
            self._async_add_entities(to_add, config_subentry_id=self._subentry_id)

    def async_unload(self) -> None:
        """Remove subscriptions when the config entry unloads."""
        self._device.remove_device_callback(self._device_callback)
        self._remove_settings_listener()
