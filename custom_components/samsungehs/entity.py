"""BlueprintEntity class."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from pysamsungnasa.protocol.factory.messages.basic import (
    DbCodeMiComMainMessage,
    ProductModelName,
    SerialNumber,
)
from pysamsungnasa.protocol.factory.types import BaseMessage

from .const import DOMAIN
from .coordinator import SamsungEhsDataUpdateCoordinator

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.config_entries import ConfigSubentry
    from pysamsungnasa.device import NasaDevice

    from .data import SamsungEhsData


def register_poll(
    data: SamsungEhsData, address: str, message_id: int, *, setting: bool = False
) -> None:
    """Poll a message that the device does not broadcast, once per address."""
    # Settings go to the slow list; a message that any entity needs live is
    # polled live only.
    live = data.messages_to_read.setdefault(address, [])
    settings = data.settings_to_read.setdefault(address, [])
    if message_id in live:
        return
    if setting:
        if message_id not in settings:
            settings.append(message_id)
        return
    if message_id in settings:
        settings.remove(message_id)
    live.append(message_id)


class SamsungEhsEntity(CoordinatorEntity[SamsungEhsDataUpdateCoordinator]):
    """Samsung EHS class."""

    _attr_has_entity_name = True

    def __init__(  # noqa: PLR0913
        self,
        coordinator: SamsungEhsDataUpdateCoordinator,
        message: type[BaseMessage] | None,
        key: str,
        subentry: ConfigSubentry,
        *,
        requires_read: bool = False,
        setting: bool = False,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self.entry_id = subentry.subentry_id
        assert subentry.unique_id is not None  # noqa: S101
        address = subentry.unique_id
        self._device_address = address
        self._attr_unique_id = f"{self.entry_id}_{self._device_address}_{key}"
        self._message = message
        if (
            requires_read
            and self._device_address is not None
            and self._message is not None
            and self._message.MESSAGE_ID is not None
        ):
            register_poll(
                coordinator.config_entry.runtime_data,
                self._device_address,
                self._message.MESSAGE_ID,
                setting=setting,
            )

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return (
            super().available
            and self._device_address
            in self.coordinator.config_entry.runtime_data.client.devices
            and self.coordinator.config_entry.runtime_data.client.client.is_connected
        )

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info."""
        model = self.get_attribute(ProductModelName)
        if model is not None and isinstance(model, dict):
            model_name = model.get("model_name", "Samsung EHS")
            model_type = model.get("model_type")
        else:
            model_name = "Samsung EHS"
            model_type = None
        serial_number = self.get_attribute(SerialNumber)
        if serial_number is None or serial_number == "ffffffffffffffffffffffffffffffff":
            serial_number = None
        else:
            serial_number = str(serial_number)
        dbcode = self.get_attribute(DbCodeMiComMainMessage)
        if dbcode is not None:
            dbcode = str(dbcode)
        return DeviceInfo(
            identifiers={
                (
                    DOMAIN,
                    f"{self.entry_id}_{self._device_address}",
                )
            },
            manufacturer="Samsung",
            name=self._device_address,
            model=model_name,
            model_id=model_type,
            sw_version=dbcode,
            serial_number=serial_number,
        )

    @property
    def _device(self) -> NasaDevice:
        """Return the device associated with this entity."""
        return self.coordinator.config_entry.runtime_data.client.devices[
            self._device_address
        ]

    def get_attribute(
        self, message: type[BaseMessage] | None = None
    ) -> str | int | float | dict | bool | None:
        """Get the attribute value for this entity."""
        if not isinstance(message, type) or (
            not issubclass(message, BaseMessage) and message is not None
        ):
            return None
        message_number = (
            self._message.MESSAGE_ID if message is None else message.MESSAGE_ID
        )
        assert message_number is not None  # noqa: S101
        if message_number is None:
            return None
        attribute = self._device.attributes.get(message_number)
        if attribute is None:
            return None
        return attribute.VALUE

    async def _async_read_back(self) -> None:
        """Read this entity's message again, e.g. right after writing it."""
        if self._message is None or self._message.MESSAGE_ID is None:
            return
        await self.coordinator.config_entry.runtime_data.client.client.nasa_read(
            [self._message.MESSAGE_ID], self._device_address
        )

    def _add_first_run_message(self, message: type[BaseMessage]) -> None:
        """Add a message to be read on first run."""
        if self._device_address is not None and message.MESSAGE_ID is not None:
            self.coordinator.config_entry.runtime_data.first_run_messages.setdefault(
                self._device_address, []
            ).append(message.MESSAGE_ID)

    def _subscribe_packet(self, message_id: int, callback: Callable[..., None]) -> None:
        """Subscribe to a parser message for this entity's lifetime."""
        parser = self.coordinator.config_entry.runtime_data.client.parser
        listener = partial(callback)
        parser.add_packet_listener(message_id, listener)
        self.async_on_remove(
            partial(parser.remove_packet_listener, message_id, listener)
        )

    async def async_added_to_hass(self) -> None:
        """Call when the entity is added to HASS."""
        await super().async_added_to_hass()
        # Even if requires read is false, we add the message anyway
        # This ensures we have at least attempted to request the latest value
        # Some messages are only sent every so often by the device
        if self._message:
            self._add_first_run_message(self._message)

        device = self._device
        device.add_device_callback(self.async_schedule_update_ha_state)
        self.async_on_remove(
            partial(device.remove_device_callback, self.async_schedule_update_ha_state)
        )
