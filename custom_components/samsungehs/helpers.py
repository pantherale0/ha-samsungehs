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
from pysamsungnasa.protocol.factory.messages.indoor import (
    DhwReferenceTemperatureMessage,
    InFsv2091UseThermostat1,
    InFsv2092UseThermostat2,
    InOperationModeMessage,
    InTargetTemperature,
    InWaterLawOffsetTemperature,
    InWaterOutletTargetTemperature,
)
from pysamsungnasa.protocol.factory.types import BaseMessage

from .const import LOGGER, WRITE_RETRIES, WRITE_VERIFY_DELAY, WRITE_VERIFY_READS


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


# FSV #5021 (0x427C) is a whole number of degrees (0-40 C). Some indoor units
# (seen on an EHS C-Kit) send and expect it in the high byte of the 2-byte
# payload, e.g. 5 C as 0x0500, which reads as 128.0 with the 0.1 C scaling.
_FSV5021_MAX = 40


def decode_fsv5021(value: Any) -> Any:
    """Return FSV #5021 in degrees, undoing the high-byte encoding if present."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return value
    raw = round(value * 10)
    if value > _FSV5021_MAX and raw >= 256 and raw % 256 == 0:  # noqa: PLR2004
        return float(raw // 256)
    return float(value)


def fsv5021_is_high_byte(value: Any) -> bool:
    """Return True if the unit reported FSV #5021 in the high-byte form."""
    return decode_fsv5021(value) != value and isinstance(value, (int, float))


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
