"""BlueprintEntity class."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from pysamsungnasa.protocol.enum import AddressClass
from pysamsungnasa.protocol.factory.messages.basic import (
    DbCodeMiComMainMessage,
    ProductModelName,
    SerialNumber,
)
from pysamsungnasa.protocol.factory.messages.indoor import (
    InGeneratedPowerLastMinute,
    TotalEnergyGenerated,
)
from pysamsungnasa.protocol.factory.messages.outdoor import (
    OutdoorCompressor1LoadMessage,
    OutdoorDefrostStatus,
    OutdoorOperationStatusMessage,
)
from pysamsungnasa.protocol.factory.types import BaseMessage

from .const import DOMAIN
from .coordinator import SamsungEhsDataUpdateCoordinator

if TYPE_CHECKING:
    from collections.abc import Iterable

    from homeassistant.config_entries import ConfigSubentry
    from pysamsungnasa.device import NasaDevice

# Messages another kind of device reports that entities of this device use.
# They are copied onto the device as they arrive, so entities read them like
# their own: the outdoor unit's status for indoor zones, the indoor unit's
# generated energy for the outdoor unit's energy and COP sensors.
MIRRORED_MESSAGES: dict[AddressClass, frozenset[type[BaseMessage]]] = {
    AddressClass.INDOOR: frozenset(
        {
            OutdoorCompressor1LoadMessage,
            OutdoorDefrostStatus,
            OutdoorOperationStatusMessage,
        }
    ),
    AddressClass.OUTDOOR: frozenset({InGeneratedPowerLastMinute, TotalEnergyGenerated}),
}


class SamsungEhsEntity(CoordinatorEntity[SamsungEhsDataUpdateCoordinator]):
    """Samsung EHS class."""

    _attr_has_entity_name = True
    # Set on entities whose state depends on every message the device reports.
    _follows_all_messages = False

    def __init__(  # noqa: PLR0913
        self,
        coordinator: SamsungEhsDataUpdateCoordinator,
        message: type[BaseMessage] | None,
        key: str,
        subentry: ConfigSubentry,
        *,
        requires_read: bool = False,
        extra_messages: Iterable[type[BaseMessage]] = (),
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self.entry_id = subentry.subentry_id
        assert subentry.unique_id is not None  # noqa: S101
        address = subentry.unique_id
        self._device_address = address
        self._attr_unique_id = f"{self.entry_id}_{self._device_address}_{key}"
        self._message = message
        self._uses_settings_coordinator = (
            coordinator is coordinator.config_entry.runtime_data.settings_coordinator
        )
        # Every message whose report can change this entity's state.
        self._state_messages: frozenset[type[BaseMessage]] = frozenset(
            (*extra_messages, *((message,) if message is not None else ()))
        )
        if (
            requires_read
            and self._device_address is not None
            and self._message is not None
            and self._message.MESSAGE_ID is not None
        ):
            coordinator.config_entry.runtime_data.register_poll(
                coordinator, self._device_address, self._message.MESSAGE_ID
            )

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        # Every entity follows the live coordinator, which owns the connection.
        return (
            self.coordinator.config_entry.runtime_data.coordinator.last_update_success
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
        """Read a setting again after writing it, ahead of its slow poll."""
        if (
            not self._uses_settings_coordinator
            or self._message is None
            or self._message.MESSAGE_ID is None
        ):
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

    def _mirror_message(self, device: NasaDevice, message: type[BaseMessage]) -> None:
        """Copy message onto device when another device reports it, once per entry."""
        data = self.coordinator.config_entry.runtime_data
        key = (device.address, message.MESSAGE_ID)
        if key in data.mirrored_messages:
            return
        data.mirrored_messages.add(key)

        def forward(**packet: object) -> None:
            if packet.get("source") != device.address:
                device.handle_packet(**packet)

        self.coordinator.config_entry.async_on_unload(
            data.client.subscribe_message(message, forward)
        )

    @callback
    def _handle_device_report(self, *_args: object, **_kwargs: object) -> None:
        """Write the new state after the device reports a message this entity uses."""
        # Not async_schedule_update_ha_state: device callbacks pass the device as
        # the first argument, which it would take as force_refresh and request a
        # coordinator poll on every report.
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Call when the entity is added to HASS."""
        await super().async_added_to_hass()
        # Even if requires read is false, we add the message anyway
        # This ensures we have at least attempted to request the latest value
        # Some messages are only sent every so often by the device
        if self._message:
            self._add_first_run_message(self._message)

        # Settings are polled slowly: also follow the live coordinator, so
        # availability changes show at once.
        if self._uses_settings_coordinator:
            live = self.coordinator.config_entry.runtime_data.coordinator
            self.async_on_remove(
                live.async_add_listener(self._handle_coordinator_update)
            )

        device = self._device
        if self._follows_all_messages:
            device.add_device_callback(self._handle_device_report)
            self.async_on_remove(
                partial(device.remove_device_callback, self._handle_device_report)
            )
            return
        mirrored = MIRRORED_MESSAGES.get(device.device_type, frozenset())
        for message in self._state_messages:
            if message in mirrored:
                self._mirror_message(device, message)
            self.async_on_remove(
                device.subscribe_message(message, self._handle_device_report)
            )
