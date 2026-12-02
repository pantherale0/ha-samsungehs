"""Samsung EHS Climate platform."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import (
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import UnitOfTemperature
from pysamsungnasa.helpers import Address
from pysamsungnasa.protocol.enum import (
    AddressClass,
    DataType,
    In3WayValve,
    InOperationMode,
    InOperationPower,
    OutdoorCompressorLoad,
    OutdoorOperationStatus,
)
from pysamsungnasa.protocol.factory.messages.indoor import (
    DhwReferenceTemperatureMessage,
    In3WayValveMessage,
    IndoorFlowTemperature,
    InFsv2091UseThermostat1,
    InFsv2092UseThermostat2,
    InOperationModeMessage,
    InOperationPowerMessage,
    InRoomTemperature,
    InTargetTemperature,
    InWaterLawOffsetTemperature,
    InWaterOutletTargetTemperature,
)
from pysamsungnasa.protocol.factory.messages.outdoor import (
    OutdoorCompressor1LoadMessage,
    OutdoorDefrostStatus,
    OutdoorOperationStatusMessage,
)

from .entity import SamsungEhsEntity
from .helpers import (
    async_set_space_heating_target_temperature,
    get_temperature_control_mode,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigSubentry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from custom_components.samsungehs.coordinator import SamsungEhsDataUpdateCoordinator

    from .data import SamsungEhsConfigEntry

EHS_OP_TO_HASS = {
    InOperationMode.AUTO: HVACMode.AUTO,
    InOperationMode.COOL: HVACMode.COOL,
    InOperationMode.HEAT: HVACMode.HEAT,
    InOperationMode.FAN: HVACMode.FAN_ONLY,
    None: HVACMode.OFF,
}

HASS_TO_EHS_OP = {v: k for k, v in EHS_OP_TO_HASS.items()}

# Outdoor unit states that set the action whatever the compressor reports.
OUTDOOR_STATUS_ACTION = {
    OutdoorOperationStatus.OP_SAFETY: HVACAction.PREHEATING,
    OutdoorOperationStatus.OP_DEICE: HVACAction.DEFROSTING,
    OutdoorOperationStatus.OP_NONSTOP_DEICE: HVACAction.DEFROSTING,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SamsungEhsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the water heater platform."""
    for subentry in entry.subentries.values():
        assert subentry.unique_id is not None  # noqa: S101
        address = Address.parse(subentry.unique_id)
        if address.class_id == AddressClass.INDOOR:
            async_add_entities(
                [
                    SamsungEhsClimate(
                        coordinator=entry.runtime_data.coordinator,
                        subentry=subentry,
                    )
                ],
                config_subentry_id=subentry.subentry_id,
            )


class SamsungEhsClimate(SamsungEhsEntity, ClimateEntity):
    """Samsung EHS Climate."""

    _attr_hvac_modes: ClassVar[list[HVACMode]] = list(EHS_OP_TO_HASS.values())
    _attr_supported_features = (
        ClimateEntityFeature.TURN_OFF
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TARGET_TEMPERATURE
    )
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_translation_key = "heating"
    _attr_target_temperature_step = 0.1

    def __init__(
        self,
        coordinator: SamsungEhsDataUpdateCoordinator,
        subentry: ConfigSubentry,
    ) -> None:
        """Initialize."""
        super().__init__(
            coordinator,
            subentry=subentry,
            message=None,
            key="heating",
        )  # No message number for this mode.

    @property
    def native_current_temperature(self) -> float | None:
        """Return current temperature."""
        if not self.available:
            return None
        control_mode = get_temperature_control_mode(self._device)
        if control_mode == "target_room_temperature":
            value = self.get_attribute(InRoomTemperature)
        elif control_mode in ("target_water_temperature", "water_law_offset"):
            value = self.get_attribute(IndoorFlowTemperature)
        else:
            return None
        return (
            float(value)
            if isinstance(value, (int, float)) and not isinstance(value, bool)
            else None
        )

    @property
    def native_target_temperature(self) -> float | None:
        """Return target temperature."""
        if not self.available:
            return None
        control_mode = get_temperature_control_mode(self._device)
        if control_mode == "target_room_temperature":
            value = self.get_attribute(InTargetTemperature)
        elif control_mode == "target_water_temperature":
            value = self.get_attribute(InWaterOutletTargetTemperature)
        elif control_mode == "water_law_offset":
            value = self.get_attribute(InWaterLawOffsetTemperature)
        else:
            return None
        return (
            float(value)
            if isinstance(value, (int, float)) and not isinstance(value, bool)
            else None
        )

    @property
    def hvac_mode(self) -> HVACMode | None:
        """Return the current operation."""
        if not self.available:
            return None
        # Unknown until power and mode have been read: a missing value is not "off".
        power = self.get_attribute(InOperationPowerMessage)
        if power is None:
            return None
        if power == InOperationPower.OFF:
            return HVACMode.OFF
        mode = self.get_attribute(InOperationModeMessage)
        if mode is None:
            return None
        return EHS_OP_TO_HASS.get(mode)

    @property
    def _valve_on_dhw_tank(self) -> bool:
        """Return True while the 3-way valve sends the heat to the DHW tank."""
        return self.get_attribute(In3WayValveMessage) == In3WayValve.TANK

    @property
    def _compressor_running(self) -> bool:
        """Return True while the outdoor unit's compressor runs."""
        # Before the first compressor report, fall back to normal operation.
        compressor = self.get_attribute(OutdoorCompressor1LoadMessage)
        if compressor is None:
            return (
                self.get_attribute(OutdoorOperationStatusMessage)
                == OutdoorOperationStatus.OP_NORMAL
            )
        return compressor == OutdoorCompressorLoad.ON

    @property
    def hvac_action(self) -> HVACAction | None:
        """Return what the zone is doing now."""
        # The zone only heats or cools while it is switched on, the 3-way valve
        # feeds it (not the DHW tank) and the compressor runs. Preheating and
        # defrosting follow the outdoor unit, but only while the zone would
        # otherwise be served, so DHW cycles do not show up on the zone.
        mode = self.hvac_mode
        if mode in (None, HVACMode.OFF):
            return None if mode is None else HVACAction.OFF
        if (
            mode not in (HVACMode.HEAT, HVACMode.COOL, HVACMode.AUTO)
            or self._valve_on_dhw_tank
        ):
            return HVACAction.IDLE
        status = self.get_attribute(OutdoorOperationStatusMessage)
        if status in OUTDOOR_STATUS_ACTION:
            return OUTDOOR_STATUS_ACTION[status]
        if not self._compressor_running:
            return HVACAction.IDLE
        return HVACAction.COOLING if mode == HVACMode.COOL else HVACAction.HEATING

    @property
    def min_temp(self) -> float | None:
        """Return the minimum temperature."""
        return -5.0

    @property
    def max_temp(self) -> float | None:
        """Return the maximum temperature."""
        return 50.0

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        await async_set_space_heating_target_temperature(
            self._device, kwargs["temperature"]
        )

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set new target operation mode."""
        if self.available:
            if hvac_mode == HVACMode.OFF:
                await self.async_turn_off()
                return
            await self._device.write_attributes(
                {
                    InOperationModeMessage: HASS_TO_EHS_OP[hvac_mode],
                    InOperationPowerMessage: InOperationPower.ON_STATE_1,
                },
                mode=DataType.REQUEST,
            )

    async def async_turn_off(self) -> None:
        """Turn the climate off."""
        await self._device.write_attribute(
            InOperationPowerMessage, InOperationPower.OFF, mode=DataType.REQUEST
        )

    async def async_turn_on(self) -> None:
        """Turn the climate on."""
        await self._device.write_attribute(
            InOperationPowerMessage, InOperationPower.ON_STATE_1, mode=DataType.REQUEST
        )

    def _handle_packet(self, *_args: Any, **__kwargs: Any) -> None:
        """Handle incoming packets."""
        self.async_schedule_update_ha_state()

    async def async_added_to_hass(self) -> None:
        """Call when the entity is added to HASS."""
        # We need to add a subscription for the outdoor operation status to determine hvac_action  # noqa: E501
        self._subscribe_packet(
            OutdoorOperationStatusMessage.MESSAGE_ID, self._device.handle_packet
        )
        self._subscribe_packet(
            OutdoorDefrostStatus.MESSAGE_ID, self._device.handle_packet
        )
        self._subscribe_packet(
            OutdoorOperationStatusMessage.MESSAGE_ID,
            self._handle_packet,
        )
        self._subscribe_packet(
            OutdoorCompressor1LoadMessage.MESSAGE_ID, self._device.handle_packet
        )
        self._subscribe_packet(
            OutdoorCompressor1LoadMessage.MESSAGE_ID, self._handle_packet
        )
        # Read initial values
        self._add_first_run_message(OutdoorOperationStatusMessage)
        self._add_first_run_message(OutdoorDefrostStatus)
        self._add_first_run_message(InOperationPowerMessage)
        self._add_first_run_message(InOperationModeMessage)
        self._add_first_run_message(InRoomTemperature)
        self._add_first_run_message(IndoorFlowTemperature)
        self._add_first_run_message(InTargetTemperature)
        self._add_first_run_message(InWaterOutletTargetTemperature)
        self._add_first_run_message(InWaterLawOffsetTemperature)
        self._add_first_run_message(InFsv2091UseThermostat1)
        self._add_first_run_message(InFsv2092UseThermostat2)
        self._add_first_run_message(DhwReferenceTemperatureMessage)
        return await super().async_added_to_hass()
