# pylint: disable=E1123
"""Samsung EHS Binary Sensor."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.components.binary_sensor.const import BinarySensorDeviceClass
from homeassistant.const import EntityCategory
from pysamsungnasa.helpers import Address
from pysamsungnasa.protocol.enum import (
    AddressClass,
    In3WayValve,
    InOperationMode,
    InThermostatStatus,
    Outdoor4WayLoad,
    OutdoorCompressorLoad,
    OutdoorOperationStatus,
)
from pysamsungnasa.protocol.factory.messages import indoor, outdoor

from .entity import SamsungEhsEntity

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigSubentry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
    from pysamsungnasa.protocol.factory.types import BaseMessage

    from .coordinator import SamsungEhsDataUpdateCoordinator
    from .data import SamsungEhsConfigEntry


class SamsungEhsBinarySensorKey(StrEnum):
    """Samsung EHS Binary Sensor Keys."""

    COMPRESSOR_RUNNING = "compressor_running"
    CIRCULATION_PUMP_RUNNING = "circulation_pump_running"
    HP_RUNNING = "hp_running"
    FOUR_WAY_VALVE = "four_way_valve"
    ZONE_1_EXTERNAL_ROOM_SENSOR_ENABLED = "zone_1_external_room_sensor_enabled"
    ZONE_2_EXTERNAL_ROOM_SENSOR_ENABLED = "zone_2_external_room_sensor_enabled"
    DEFROST = "defrost"

    INDOOR_DHW_ON = "indoor_dhw_on"
    INDOOR_HEATING_ON = "indoor_heating_on"
    INDOOR_COOLING_ON = "indoor_cooling_on"
    INDOOR_BOOSTER_HEATER_ON = "indoor_booster_heater_on"
    INDOOR_Z1_HEATING_ON = "indoor_z1_heating_on"
    INDOOR_Z2_HEATING_ON = "indoor_z2_heating_on"
    INDOOR_THERMO_ON = "indoor_thermo_on"
    DHW_HEATING = "dhw_heating"


@dataclass(frozen=True, kw_only=True)
class SamsungEhsBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Description for Samsung EHS binary sensor entities."""

    requires_read: bool = False
    use_settings_coordinator: bool = False
    message: type[BaseMessage] | None = None
    messages_expected_value: Any | None = None


# Define entity description for outdoor unit
OUTDOOR_ENTITY_DESCRIPTIONS = (
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.COMPRESSOR_RUNNING,
        translation_key=SamsungEhsBinarySensorKey.COMPRESSOR_RUNNING,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=outdoor.OutdoorCompressor1LoadMessage,
        messages_expected_value=OutdoorCompressorLoad.ON,
        requires_read=True,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.HP_RUNNING,
        translation_key=SamsungEhsBinarySensorKey.HP_RUNNING,
        device_class=BinarySensorDeviceClass.RUNNING,
        messages_expected_value=OutdoorOperationStatus.OP_NORMAL,
        message=outdoor.OutdoorOperationStatusMessage,
    ),
    # Same states the climate entity reports as defrosting.
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.DEFROST,
        translation_key=SamsungEhsBinarySensorKey.DEFROST,
        device_class=BinarySensorDeviceClass.RUNNING,
        messages_expected_value=frozenset(
            {OutdoorOperationStatus.OP_DEICE, OutdoorOperationStatus.OP_NONSTOP_DEICE}
        ),
        message=outdoor.OutdoorOperationStatusMessage,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.FOUR_WAY_VALVE,
        translation_key=SamsungEhsBinarySensorKey.FOUR_WAY_VALVE,
        entity_category=EntityCategory.DIAGNOSTIC,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=outdoor.OutdoorLoad4WayValveMessage,
        messages_expected_value=Outdoor4WayLoad.ON,
    ),
)

# Define entiry descriptions for a indoor unit
INDOOR_ENTITY_DESCRIPTIONS = (
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.ZONE_1_EXTERNAL_ROOM_SENSOR_ENABLED,
        translation_key=SamsungEhsBinarySensorKey.ZONE_1_EXTERNAL_ROOM_SENSOR_ENABLED,
        message=indoor.InRoomTempSensorMessage,
        messages_expected_value=True,
        requires_read=True,
        use_settings_coordinator=True,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.ZONE_2_EXTERNAL_ROOM_SENSOR_ENABLED,
        translation_key=SamsungEhsBinarySensorKey.ZONE_2_EXTERNAL_ROOM_SENSOR_ENABLED,
        message=indoor.InRoomTempSensorZone2Message,
        messages_expected_value=True,
        requires_read=True,
        use_settings_coordinator=True,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.INDOOR_DHW_ON,
        translation_key=SamsungEhsBinarySensorKey.INDOOR_DHW_ON,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=indoor.InDhwOperating,
        messages_expected_value=True,
        requires_read=True,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.INDOOR_HEATING_ON,
        translation_key=SamsungEhsBinarySensorKey.INDOOR_HEATING_ON,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=indoor.InOperationModeMessage,
        messages_expected_value=InOperationMode.HEAT,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.INDOOR_COOLING_ON,
        translation_key=SamsungEhsBinarySensorKey.INDOOR_COOLING_ON,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=indoor.InOperationModeMessage,
        messages_expected_value=InOperationMode.COOL,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.INDOOR_BOOSTER_HEATER_ON,
        translation_key=SamsungEhsBinarySensorKey.INDOOR_BOOSTER_HEATER_ON,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=indoor.InBoosterHeaterMessage,
        messages_expected_value=True,
        requires_read=True,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.INDOOR_Z1_HEATING_ON,
        translation_key=SamsungEhsBinarySensorKey.INDOOR_Z1_HEATING_ON,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=indoor.InThermostatZone1Status,
        messages_expected_value=InThermostatStatus.HEAT,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.INDOOR_Z2_HEATING_ON,
        translation_key=SamsungEhsBinarySensorKey.INDOOR_Z2_HEATING_ON,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=indoor.InThermostatZone2Status,
        messages_expected_value=InThermostatStatus.HEAT,
    ),
    SamsungEhsBinarySensorEntityDescription(
        key=SamsungEhsBinarySensorKey.INDOOR_THERMO_ON,
        translation_key=SamsungEhsBinarySensorKey.INDOOR_THERMO_ON,
        device_class=BinarySensorDeviceClass.RUNNING,
        message=indoor.InStateThermo,
        messages_expected_value=True,
    ),
)


async def async_setup_entry(
    _: HomeAssistant,
    entry: SamsungEhsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensor platform."""
    # Register devices in the device registry
    for subentry in entry.subentries.values():
        if not isinstance(subentry.unique_id, str):
            continue
        address = Address.parse(subentry.unique_id)
        if address.class_id == AddressClass.OUTDOOR:
            # Add outdoor sensors
            async_add_entities(
                (
                    SamsungEhsBinarySensor(
                        coordinator=entry.runtime_data.coordinator_for(
                            entity_description
                        ),
                        entity_description=entity_description,
                        subentry=subentry,
                    )
                    for entity_description in OUTDOOR_ENTITY_DESCRIPTIONS
                ),
                config_subentry_id=subentry.subentry_id,
            )
        elif address.class_id == AddressClass.INDOOR:
            # Add indoor sensors
            async_add_entities(
                (
                    SamsungEhsBinarySensor(
                        coordinator=entry.runtime_data.coordinator_for(
                            entity_description
                        ),
                        entity_description=entity_description,
                        subentry=subentry,
                    )
                    for entity_description in INDOOR_ENTITY_DESCRIPTIONS
                ),
                config_subentry_id=subentry.subentry_id,
            )
            async_add_entities(
                [
                    SamsungEhsDhwHeatingBinarySensor(
                        coordinator=entry.runtime_data.coordinator,
                        subentry=subentry,
                    )
                ],
                config_subentry_id=subentry.subentry_id,
            )


class SamsungEhsBinarySensor(SamsungEhsEntity, BinarySensorEntity):
    """samsungehs binary_sensor class."""

    def __init__(
        self,
        coordinator: SamsungEhsDataUpdateCoordinator,
        entity_description: SamsungEhsBinarySensorEntityDescription,
        subentry: ConfigSubentry,
    ) -> None:
        """Initialize the sensor class."""
        super().__init__(
            coordinator,
            subentry=subentry,
            message=entity_description.message,
            key=entity_description.key,
            requires_read=entity_description.requires_read,
        )
        self.entity_description: SamsungEhsBinarySensorEntityDescription = (
            entity_description
        )

    @property
    def is_on(self) -> bool | None:
        """Return true if the binary_sensor is on."""
        if not self.available:
            return None
        expected = self.entity_description.messages_expected_value
        value = self.get_attribute(self.entity_description.message)
        if value is None:
            return None
        if isinstance(expected, frozenset):
            return value in expected
        return expected == value


# Every message hot water heating depends on. The outdoor compressor report is
# copied onto the indoor device by the entity base class.
DHW_HEATING_MESSAGES: tuple[type[BaseMessage], ...] = (
    indoor.InDhwWaterHeaterPower,
    indoor.In3WayValveMessage,
    outdoor.OutdoorCompressor1LoadMessage,
)


class SamsungEhsDhwHeatingBinarySensor(SamsungEhsEntity, BinarySensorEntity):
    """On while the heat pump is heating the DHW tank."""

    # DHW power on, 3-way valve on the tank and the outdoor compressor running.
    # The indoor unit's own "DHW operating" flag follows the valve, so it is
    # already on while the compressor is still starting, and the water heater
    # entity only shows the DHW mode, not whether heat is being made.
    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_translation_key = SamsungEhsBinarySensorKey.DHW_HEATING

    def __init__(
        self,
        coordinator: SamsungEhsDataUpdateCoordinator,
        subentry: ConfigSubentry,
    ) -> None:
        """Initialize the sensor class."""
        super().__init__(
            coordinator,
            subentry=subentry,
            message=None,
            key=SamsungEhsBinarySensorKey.DHW_HEATING,
            extra_messages=DHW_HEATING_MESSAGES,
        )

    @property
    def is_on(self) -> bool | None:
        """Return True while the heat pump heats the DHW tank."""
        if not self.available:
            return None
        power = self.get_attribute(indoor.InDhwWaterHeaterPower)
        valve = self.get_attribute(indoor.In3WayValveMessage)
        if power is False or (valve is not None and valve != In3WayValve.TANK):
            return False
        compressor = self.get_attribute(outdoor.OutdoorCompressor1LoadMessage)
        if power is None or valve is None or compressor is None:
            return None
        return compressor == OutdoorCompressorLoad.ON

    async def async_added_to_hass(self) -> None:
        """Call when the entity is added to HASS."""
        for message in DHW_HEATING_MESSAGES:
            self._add_first_run_message(message)
        await super().async_added_to_hass()
