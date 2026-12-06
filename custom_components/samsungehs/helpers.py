"""Samsung EHS helper functions."""

from typing import Any

from homeassistant.exceptions import HomeAssistantError
from pysamsungnasa.device import NasaDevice
from pysamsungnasa.protocol.enum import (
    DataType,
    DhwReferenceTemp,
    InOperationMode,
    InUseThermostat,
    SamsungEnum,
)
from pysamsungnasa.protocol.enum import (
    InFsv3011EnableDhw as InFsv3011EnableDhwEnum,
)
from pysamsungnasa.protocol.factory.messages.indoor import (
    DhwReferenceTemperatureMessage,
    InFsv2091UseThermostat1,
    InFsv2092UseThermostat2,
    InFsv3011EnableDhw,
    InOperationModeMessage,
    InTargetTemperature,
    InWaterLawOffsetTemperature,
    InWaterOutletTargetTemperature,
)
from pysamsungnasa.protocol.factory.types import BaseMessage

from .const import LOGGER, WRITE_RETRIES, WRITE_VERIFY_DELAY, WRITE_VERIFY_READS

DHW_ENABLED_VALUES = (
    InFsv3011EnableDhwEnum.YES_THERMO_ON,
    InFsv3011EnableDhwEnum.YES_THERMO_OFF,
)


def is_dhw_enabled(device: NasaDevice) -> bool | None:
    """Return the configured DHW state, or None when FSV 3011 is unknown."""
    attribute = device.attributes.get(InFsv3011EnableDhw.MESSAGE_ID)
    value = attribute.VALUE if attribute is not None else None
    if not isinstance(value, InFsv3011EnableDhwEnum):
        return None
    if value in DHW_ENABLED_VALUES:
        return True
    if value is InFsv3011EnableDhwEnum.NO:
        return False
    return None


def get_temperature_control_mode(device: NasaDevice) -> str | None:
    """
    Return the temperature control mode of the device.

    Modes: target water temperature, target room temperature, water law offset.
    """
    thermostat_settings = [
        device.attributes.get(message.MESSAGE_ID)
        for message in (InFsv2091UseThermostat1, InFsv2092UseThermostat2)
    ]
    operation = device.attributes.get(InOperationModeMessage.MESSAGE_ID)
    reference = device.attributes.get(DhwReferenceTemperatureMessage.MESSAGE_ID)

    if any(setting is None or setting.VALUE is None for setting in thermostat_settings):
        return None

    if any(
        setting.VALUE is not InUseThermostat.NOT_USED for setting in thermostat_settings
    ) or (operation is not None and operation.VALUE == InOperationMode.AUTO):
        return "water_law_offset"

    if operation is None or operation.VALUE not in (
        InOperationMode.HEAT,
        InOperationMode.COOL,
    ):
        return None

    if reference is None:
        return None

    return {
        DhwReferenceTemp.ROOM: "target_room_temperature",
        DhwReferenceTemp.WATER_OUT: "target_water_temperature",
    }.get(reference.VALUE)


async def async_set_space_heating_target_temperature(
    device: NasaDevice, temperature: float
) -> None:
    """Set the space heating target using the configured temperature control."""
    if get_temperature_control_mode(device) == "target_water_temperature":
        await async_write_verified(
            device, {InWaterOutletTargetTemperature: temperature}
        )
    elif get_temperature_control_mode(device) == "water_law_offset":
        await async_write_verified(device, {InWaterLawOffsetTemperature: temperature})
    elif get_temperature_control_mode(device) == "target_room_temperature":
        await async_write_verified(device, {InTargetTemperature: temperature})
    else:
        return


def get_dict_value(
    message: BaseMessage,
    key: str,
    default: Any = None,
) -> Any:
    """Get a value from a message attribute that is a dictionary."""
    if message.VALUE is None:
        return default
    value = message.VALUE
    if not isinstance(value, dict):
        return value
    return value.get(key, default)


def convert_enum_to_select_options(enum_class: type[SamsungEnum]) -> list[str]:
    """Convert a SamsungEnum class to a list of select options."""
    return [member.name.lower() for member in enum_class]


async def async_write_verified(
    device: NasaDevice, values: dict[type[BaseMessage], Any]
) -> None:
    """
    Send values as one NASA request and confirm the unit applied them.

    The library reads the values back and resends once if the unit did not
    apply them. A write known to have failed raises HomeAssistantError. One that
    could not be read back is only logged, and one replaced by a newer command
    is left to that command.
    """
    result = await device.write_attributes_confirmed(
        values,
        mode=DataType.REQUEST,
        verify=True,
        verify_delay=WRITE_VERIFY_DELAY,
        verify_attempts=WRITE_VERIFY_READS,
        retries=WRITE_RETRIES,
    )
    if result.verified or result.outcome == "superseded":
        return
    names = ", ".join(message.__name__ for message in values)
    if result.verified is False:
        msg = f"The heat pump did not apply {names}"
    elif result.outcome == "nack":
        msg = f"The heat pump rejected {names}"
    elif result.outcome == "failed":
        msg = f"{names} could not be sent to the heat pump"
    else:
        LOGGER.warning("Write of %s could not be confirmed (%s)", names, result.outcome)
        return
    raise HomeAssistantError(msg)
