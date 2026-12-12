# pylint: disable=E1123
"""Number platform for Samsung EHS integration."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import PERCENTAGE, UnitOfPower, UnitOfTemperature, UnitOfTime
from pysamsungnasa.helpers import Address
from pysamsungnasa.protocol.enum import (
    AddressClass,
    DataType,
)
from pysamsungnasa.protocol.factory.messages.indoor import (
    InFsv1051Message,
    InFsv1061Message,
    InFsv1063Message,
    InFsv2011OutdoorTempHeatingMax,
    InFsv2012OutdoorTempHeatingMin,
    InFsv2021WaterOutTempWL1HeatingMax,
    InFsv2022WaterOutTempWL1HeatingMin,
    InFsv2031WaterOutTempWL2HeatingMax,
    InFsv2032WaterOutTempWL2HeatingMin,
    InFsv3021,
    InFsv3022,
    InFsv3023,
    InFsv3025,
    InFsv3043,
    InFsv3044,
    InFsv3045,
    InFsv3046,
    InFsv3083,
    InFsv4012,
    InFsv4013,
    InFsv4024,
    InFsv4025,
    InFsv4042,
    InFsv4043,
    InFsv4044,
    InFsv4045,
    InFsv4046,
    InFsv4052,
    InFsv5011Message,
    InFsv5012Message,
    InFsv5013Message,
    InFsv5014Message,
    InFsv5015Message,
    InFsv5016Message,
    InFsv5017Message,
    InFsv5018Message,
    InFsv5019Message,
    InFsv5021,
    InFsv5023,
    InFsv5051,
    InFsv5082,
    InFsv5083,
    InFsv5092,
    InFsv5093,
    InOutdoorCompressorFrequencyRateControlMessage,
)

from .entity import SamsungEhsEntity
from .helpers import get_dict_value

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

    from homeassistant.config_entries import ConfigSubentry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
    from pysamsungnasa.device import NasaDevice
    from pysamsungnasa.protocol.factory.types import BaseMessage

    from .coordinator import SamsungEhsDataUpdateCoordinator
    from .data import SamsungEhsConfigEntry


class SamsungEHSNumberKey(StrEnum):
    """Samsung EHS Number Keys."""

    FREQUENCY_RATIO_CONTROL_PERCENT = "frequency_ratio_control_percent"
    FSV1061_LWT_HYSTERESIS_HEATING = "fsv1061_lwt_hysteresis_heating"
    FSV1063_ROOMSTAT_HYSTERESIS_HEATING = "fsv1063_roomstat_hysteresis_heating"
    DHW_DISINFECTION_START_HOUR = "dhw_disinfection_start_hour"
    DHW_DISINFECTION_TARGET_TEMPERATURE = "dhw_disinfection_target_temperature"
    DHW_DISINFECTION_DURATION_MINUTES = "dhw_disinfection_duration_minutes"
    DHW_DISINFECTION_MAX_HOURS = "dhw_disinfection_max_hours"
    DHW_MAX_OPERATION_TIME = "dhw_max_operation_time"
    FSV1051_DHW_TANK_MAX_SET_POINT = "fsv1051_dhw_tank_max_set_point"
    FSV3021_DHW_HEAT_PUMP_MAX_TEMP = "fsv3021_dhw_heat_pump_max_temp"
    FSV3022_DHW_HP_STOP_TEMP_DIFF = "fsv3022_dhw_hp_stop_temp_diff"
    FSV3023_DHW_HP_START_TEMP_DIFF = "fsv3023_dhw_hp_start_temp_diff"
    FSV4012_OUTDOOR_TEMP_PRIORITY = "fsv4012_outdoor_temp_priority"
    FSV4024_BACKUP_HEATER_THRESHOLD_TEMP = "fsv4024_backup_heater_threshold_temp"
    FSV4025_DEFROST_BACKUP_TEMP = "fsv4025_defrost_backup_temp"
    FSV4042_TARGET_DELTA_T_HEATING = "fsv4042_target_delta_t_heating"
    FSV4043_TARGET_DELTA_T_COOLING = "fsv4043_target_delta_t_cooling"
    FSV4044_MIXING_VALVE_CONTROL_FACTOR = "fsv4044_mixing_valve_control_factor"
    FSV4045_MIXING_VALVE_CONTROL_INTERVAL = "fsv4045_mixing_valve_control_interval"
    FSV4046_MIXING_VALVE_RUNNING_TIME = "fsv4046_mixing_valve_running_time"
    INVERTER_PUMP_TARGET_DELTA_T = "inverter_pump_target_delta_t"
    FSV2011_OUTDOOR_TEMP_HEATING_MAX = "fsv2011_outdoor_temp_heating_max"
    FSV2012_OUTDOOR_TEMP_HEATING_MIN = "fsv2012_outdoor_temp_heating_min"
    FSV2031_WATER_OUT_TEMP_WL2_HEATING_MAX = "fsv2031_water_out_temp_wl2_heating_max"
    FSV2032_WATER_OUT_TEMP_WL2_HEATING_MIN = "fsv2032_water_out_temp_wl2_heating_min"
    FSV2021_WATER_OUT_TEMP_WL1_HEATING_MAX = "fsv2021_water_out_temp_wl1_heating_max"
    FSV2022_WATER_OUT_TEMP_WL1_HEATING_MIN = "fsv2022_water_out_temp_wl1_heating_min"
    FSV3083_BSH_CAPACITY = "fsv3083_bsh_capacity"
    FSV5011_OUTING_MODE_WATER_OUT_TEMP_COOLING = (
        "fsv5011_outing_mode_water_out_temp_cooling"
    )
    FSV5012_OUTING_MODE_ROOM_TEMP_COOLING = "fsv5012_outing_mode_room_temp_cooling"
    FSV5013_OUTING_MODE_WATER_OUT_TEMP_HEATING = (
        "fsv5013_outing_mode_water_out_temp_heating"
    )
    FSV5014_OUTING_MODE_ROOM_TEMP_HEATING = "fsv5014_outing_mode_room_temp_heating"
    FSV5015_OUTING_MODE_AUTO_COOL_WL1_WATER_TEMP = (
        "fsv5015_outing_mode_auto_cool_wl1_water_temp"
    )
    FSV5016_OUTING_MODE_AUTO_COOL_WL2_WATER_TEMP = (
        "fsv5016_outing_mode_auto_cool_wl2_water_temp"
    )
    FSV5017_OUTING_MODE_AUTO_HEAT_WL1_WATER_TEMP = (
        "fsv5017_outing_mode_auto_heat_wl1_water_temp"
    )
    FSV5018_OUTING_MODE_AUTO_HEAT_WL2_WATER_TEMP = (
        "fsv5018_outing_mode_auto_heat_wl2_water_temp"
    )
    FSV5019_OUTING_MODE_TARGET_TANK_TEMP = "fsv5019_outing_mode_target_tank_temp"
    FSV5021_DHW_SAVING_TEMP_OFFSET = "fsv5021_dhw_saving_temp_offset"
    FSV5023_DHW_SAVING_THERMO_ON_TEMP = "fsv5023_dhw_saving_thermo_on_temp"
    FSV5082_PV_CONTROL_COOL_TEMP_SHIFT = "fsv5082_pv_control_cool_temp_shift"
    FSV5083_PV_CONTROL_HEAT_TEMP_SHIFT = "fsv5083_pv_control_heat_temp_shift"
    FSV5092_SMART_GRID_HEAT_TEMP_SHIFT = "fsv5092_smart_grid_heat_temp_shift"
    FSV5093_SMART_GRID_DHW_TEMP_SHIFT = "fsv5093_smart_grid_dhw_temp_shift"
    FSV4013_HEAT_OFF_TEMP = "fsv4013_heat_off_temp"


@dataclass(frozen=True, kw_only=True)
class SamsungEHSNumberEntityDescription(NumberEntityDescription):
    """Describes Samsung EHS number entity."""

    message: type[BaseMessage] | None = None
    write_fn: (
        Callable[[NasaDevice, float], Coroutine[NasaDevice, float, None]] | None
    ) = None
    available_fn: Callable[[SamsungEhsEntity], bool] | None = None
    value_fn: Callable[[NasaDevice], float | None] | None = None
    requires_read: bool = False
    use_settings_coordinator: bool = True
    # Other messages available_fn or value_fn read, besides message.
    messages: tuple[type[BaseMessage], ...] = ()


NUMBERS: tuple[SamsungEHSNumberEntityDescription, ...] = (
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FREQUENCY_RATIO_CONTROL_PERCENT,
        message=InOutdoorCompressorFrequencyRateControlMessage,
        write_fn=lambda device, value: device.write_attribute(
            InOutdoorCompressorFrequencyRateControlMessage,
            value={"frequency_ratio_percent": int(value)},
            mode=DataType.REQUEST,
        ),
        value_fn=lambda device: (
            get_dict_value(
                device.attributes[
                    InOutdoorCompressorFrequencyRateControlMessage.MESSAGE_ID
                ],
                "frequency_ratio_percent",
            )
            if InOutdoorCompressorFrequencyRateControlMessage.MESSAGE_ID is not None
            else None
        ),
        translation_key=SamsungEHSNumberKey.FREQUENCY_RATIO_CONTROL_PERCENT,
        requires_read=True,
        native_step=10.0,
        native_min_value=50.0,
        native_max_value=150.0,
        native_unit_of_measurement=PERCENTAGE,
        available_fn=lambda entity: (
            entity.get_attribute(InFsv5051) is not None
            and bool(entity.get_attribute(InFsv5051))
        ),
        messages=(InFsv5051,),
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.DHW_DISINFECTION_START_HOUR,
        message=InFsv3043,
        write_fn=lambda device, value: device.write_attribute(
            InFsv3043,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.DHW_DISINFECTION_START_HOUR,
        requires_read=True,
        native_step=1.0,
        native_min_value=0.0,
        native_max_value=23.0,
        native_unit_of_measurement=UnitOfTime.HOURS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.DHW_DISINFECTION_TARGET_TEMPERATURE,
        message=InFsv3044,
        write_fn=lambda device, value: device.write_attribute(
            InFsv3044,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.DHW_DISINFECTION_TARGET_TEMPERATURE,
        requires_read=True,
        native_step=1.0,
        native_min_value=40.0,
        native_max_value=70.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.DHW_DISINFECTION_DURATION_MINUTES,
        message=InFsv3045,
        write_fn=lambda device, value: device.write_attribute(
            InFsv3045,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.DHW_DISINFECTION_DURATION_MINUTES,
        requires_read=True,
        native_step=1.0,
        native_min_value=5.0,
        native_max_value=60.0,
        native_unit_of_measurement=UnitOfTime.MINUTES,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.DHW_DISINFECTION_MAX_HOURS,
        message=InFsv3046,
        write_fn=lambda device, value: device.write_attribute(
            InFsv3046,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.DHW_DISINFECTION_MAX_HOURS,
        requires_read=True,
        native_step=1.0,
        native_min_value=1.0,
        native_max_value=24.0,
        native_unit_of_measurement=UnitOfTime.HOURS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV3083_BSH_CAPACITY,
        message=InFsv3083,
        translation_key=SamsungEHSNumberKey.FSV3083_BSH_CAPACITY,
        requires_read=True,
        native_step=1.0,
        native_min_value=1.0,
        native_max_value=6.0,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.DHW_MAX_OPERATION_TIME,
        message=InFsv3025,
        write_fn=lambda device, value: device.write_attribute(
            InFsv3025,
            value=value,
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.DHW_MAX_OPERATION_TIME,
        requires_read=True,
        native_step=0.1,
        native_min_value=5.0,
        native_max_value=95.0,
        native_unit_of_measurement=UnitOfTime.MINUTES,
    ),
    # FSV #1051: upper limit for the hot-water set point; the controller clamps the
    # water heater target to it.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV1051_DHW_TANK_MAX_SET_POINT,
        message=InFsv1051Message,
        translation_key=SamsungEHSNumberKey.FSV1051_DHW_TANK_MAX_SET_POINT,
        requires_read=True,
        native_step=1.0,
        native_min_value=50.0,
        native_max_value=70.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #3021: highest water temperature the heat pump makes for hot water
    # (THP MAX); above it the booster heater takes over.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV3021_DHW_HEAT_PUMP_MAX_TEMP,
        message=InFsv3021,
        translation_key=SamsungEHSNumberKey.FSV3021_DHW_HEAT_PUMP_MAX_TEMP,
        requires_read=True,
        native_step=1.0,
        native_min_value=45.0,
        native_max_value=55.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #3022: heat pump DHW stop temperature difference (THP OFF = THP MAX + value).
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV3022_DHW_HP_STOP_TEMP_DIFF,
        message=InFsv3022,
        translation_key=SamsungEHSNumberKey.FSV3022_DHW_HP_STOP_TEMP_DIFF,
        requires_read=True,
        native_step=1.0,
        native_min_value=0.0,
        native_max_value=10.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #3023: heat pump DHW restart temperature difference
    # (THP ON = THP OFF - value).
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV3023_DHW_HP_START_TEMP_DIFF,
        message=InFsv3023,
        translation_key=SamsungEHSNumberKey.FSV3023_DHW_HP_START_TEMP_DIFF,
        requires_read=True,
        native_step=1.0,
        native_min_value=5.0,
        native_max_value=30.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #4012: outdoor temperature at which heating takes priority over DHW.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4012_OUTDOOR_TEMP_PRIORITY,
        message=InFsv4012,
        translation_key=SamsungEHSNumberKey.FSV4012_OUTDOOR_TEMP_PRIORITY,
        requires_read=True,
        native_step=1.0,
        native_min_value=-15.0,
        native_max_value=20.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #4024: outdoor temperature below which the backup heater may run.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4024_BACKUP_HEATER_THRESHOLD_TEMP,
        message=InFsv4024,
        translation_key=SamsungEHSNumberKey.FSV4024_BACKUP_HEATER_THRESHOLD_TEMP,
        requires_read=True,
        native_step=1.0,
        native_min_value=-25.0,
        native_max_value=35.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #4025: water temperature below which the backup heater runs during defrost.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4025_DEFROST_BACKUP_TEMP,
        message=InFsv4025,
        translation_key=SamsungEHSNumberKey.FSV4025_DEFROST_BACKUP_TEMP,
        requires_read=True,
        native_step=5.0,
        native_min_value=10.0,
        native_max_value=55.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #4042: mixing valve target delta-T for heating.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4042_TARGET_DELTA_T_HEATING,
        message=InFsv4042,
        translation_key=SamsungEHSNumberKey.FSV4042_TARGET_DELTA_T_HEATING,
        requires_read=True,
        native_step=1.0,
        native_min_value=5.0,
        native_max_value=15.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #4043: mixing valve target delta-T for cooling.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4043_TARGET_DELTA_T_COOLING,
        message=InFsv4043,
        translation_key=SamsungEHSNumberKey.FSV4043_TARGET_DELTA_T_COOLING,
        requires_read=True,
        native_step=1.0,
        native_min_value=5.0,
        native_max_value=15.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #4044: mixing valve control factor.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4044_MIXING_VALVE_CONTROL_FACTOR,
        message=InFsv4044,
        write_fn=lambda device, value: device.write_attribute(
            InFsv4044,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.FSV4044_MIXING_VALVE_CONTROL_FACTOR,
        requires_read=True,
        native_step=1.0,
        native_min_value=1.0,
        native_max_value=5.0,
    ),
    # FSV #4045: mixing valve control interval.
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4045_MIXING_VALVE_CONTROL_INTERVAL,
        message=InFsv4045,
        write_fn=lambda device, value: device.write_attribute(
            InFsv4045,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.FSV4045_MIXING_VALVE_CONTROL_INTERVAL,
        requires_read=True,
        native_step=1.0,
        native_min_value=1.0,
        native_max_value=30.0,
        native_unit_of_measurement=UnitOfTime.MINUTES,
    ),
    # FSV #4046: mixing valve running time, in units of 10 s (9 = 90 s).
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4046_MIXING_VALVE_RUNNING_TIME,
        message=InFsv4046,
        write_fn=lambda device, value: device.write_attribute(
            InFsv4046,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.FSV4046_MIXING_VALVE_RUNNING_TIME,
        requires_read=True,
        native_step=3.0,
        native_min_value=6.0,
        native_max_value=24.0,
    ),
    # FSV #1061: heating restarts when the leaving water falls this far below its target
    # (the controller only reports it on request, hence requires_read).
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV1061_LWT_HYSTERESIS_HEATING,
        message=InFsv1061Message,
        translation_key=SamsungEHSNumberKey.FSV1061_LWT_HYSTERESIS_HEATING,
        requires_read=True,
        native_step=0.5,
        native_min_value=0.5,
        native_max_value=4.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    # FSV #1063: room thermostat hysteresis for heating (restart at target - value).
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV1063_ROOMSTAT_HYSTERESIS_HEATING,
        message=InFsv1063Message,
        translation_key=SamsungEHSNumberKey.FSV1063_ROOMSTAT_HYSTERESIS_HEATING,
        requires_read=True,
        native_step=0.5,
        native_min_value=0.0,
        native_max_value=7.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV2011_OUTDOOR_TEMP_HEATING_MAX,
        message=InFsv2011OutdoorTempHeatingMax,
        translation_key=SamsungEHSNumberKey.FSV2011_OUTDOOR_TEMP_HEATING_MAX,
        requires_read=True,
        native_step=1.0,
        native_min_value=-20.0,
        native_max_value=5.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV2012_OUTDOOR_TEMP_HEATING_MIN,
        message=InFsv2012OutdoorTempHeatingMin,
        translation_key=SamsungEHSNumberKey.FSV2012_OUTDOOR_TEMP_HEATING_MIN,
        requires_read=True,
        native_step=1.0,
        native_min_value=10.0,
        native_max_value=20.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV2031_WATER_OUT_TEMP_WL2_HEATING_MAX,
        message=InFsv2031WaterOutTempWL2HeatingMax,
        translation_key=SamsungEHSNumberKey.FSV2031_WATER_OUT_TEMP_WL2_HEATING_MAX,
        requires_read=True,
        native_step=1.0,
        native_min_value=17.0,
        native_max_value=65.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV2032_WATER_OUT_TEMP_WL2_HEATING_MIN,
        message=InFsv2032WaterOutTempWL2HeatingMin,
        translation_key=SamsungEHSNumberKey.FSV2032_WATER_OUT_TEMP_WL2_HEATING_MIN,
        requires_read=True,
        native_step=1.0,
        native_min_value=17.0,
        native_max_value=65.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV2021_WATER_OUT_TEMP_WL1_HEATING_MAX,
        message=InFsv2021WaterOutTempWL1HeatingMax,
        write_fn=lambda device, value: device.write_attribute(
            InFsv2021WaterOutTempWL1HeatingMax,
            value=value,
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.FSV2021_WATER_OUT_TEMP_WL1_HEATING_MAX,
        requires_read=True,
        native_step=0.1,
        native_min_value=17.0,
        native_max_value=65.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV2022_WATER_OUT_TEMP_WL1_HEATING_MIN,
        message=InFsv2022WaterOutTempWL1HeatingMin,
        write_fn=lambda device, value: device.write_attribute(
            InFsv2022WaterOutTempWL1HeatingMin,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.FSV2022_WATER_OUT_TEMP_WL1_HEATING_MIN,
        requires_read=True,
        native_step=1.0,
        native_min_value=17.0,
        native_max_value=65.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV4013_HEAT_OFF_TEMP,
        message=InFsv4013,
        translation_key=SamsungEHSNumberKey.FSV4013_HEAT_OFF_TEMP,
        requires_read=True,
        native_step=0.1,
        native_min_value=10.0,
        native_max_value=35.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.INVERTER_PUMP_TARGET_DELTA_T,
        message=InFsv4052,
        write_fn=lambda device, value: device.write_attribute(
            InFsv4052,
            value=int(value),
            mode=DataType.REQUEST,
        ),
        translation_key=SamsungEHSNumberKey.INVERTER_PUMP_TARGET_DELTA_T,
        requires_read=True,
        native_step=1.0,
        native_min_value=2.0,
        native_max_value=8.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5011_OUTING_MODE_WATER_OUT_TEMP_COOLING,
        message=InFsv5011Message,
        translation_key=SamsungEHSNumberKey.FSV5011_OUTING_MODE_WATER_OUT_TEMP_COOLING,
        requires_read=True,
        native_step=1.0,
        native_min_value=5.0,
        native_max_value=25.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5012_OUTING_MODE_ROOM_TEMP_COOLING,
        message=InFsv5012Message,
        translation_key=SamsungEHSNumberKey.FSV5012_OUTING_MODE_ROOM_TEMP_COOLING,
        requires_read=True,
        native_step=1.0,
        native_min_value=18.0,
        native_max_value=30.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5013_OUTING_MODE_WATER_OUT_TEMP_HEATING,
        message=InFsv5013Message,
        translation_key=SamsungEHSNumberKey.FSV5013_OUTING_MODE_WATER_OUT_TEMP_HEATING,
        requires_read=True,
        native_step=1.0,
        native_min_value=15.0,
        native_max_value=55.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5014_OUTING_MODE_ROOM_TEMP_HEATING,
        message=InFsv5014Message,
        translation_key=SamsungEHSNumberKey.FSV5014_OUTING_MODE_ROOM_TEMP_HEATING,
        requires_read=True,
        native_step=1.0,
        native_min_value=16.0,
        native_max_value=30.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5015_OUTING_MODE_AUTO_COOL_WL1_WATER_TEMP,
        message=InFsv5015Message,
        translation_key=SamsungEHSNumberKey.FSV5015_OUTING_MODE_AUTO_COOL_WL1_WATER_TEMP,
        requires_read=True,
        native_step=1.0,
        native_min_value=5.0,
        native_max_value=25.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5016_OUTING_MODE_AUTO_COOL_WL2_WATER_TEMP,
        message=InFsv5016Message,
        translation_key=SamsungEHSNumberKey.FSV5016_OUTING_MODE_AUTO_COOL_WL2_WATER_TEMP,
        requires_read=True,
        native_step=1.0,
        native_min_value=5.0,
        native_max_value=25.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5017_OUTING_MODE_AUTO_HEAT_WL1_WATER_TEMP,
        message=InFsv5017Message,
        translation_key=SamsungEHSNumberKey.FSV5017_OUTING_MODE_AUTO_HEAT_WL1_WATER_TEMP,
        requires_read=True,
        native_step=1.0,
        native_min_value=15.0,
        native_max_value=55.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5018_OUTING_MODE_AUTO_HEAT_WL2_WATER_TEMP,
        message=InFsv5018Message,
        translation_key=SamsungEHSNumberKey.FSV5018_OUTING_MODE_AUTO_HEAT_WL2_WATER_TEMP,
        requires_read=True,
        native_step=1.0,
        native_min_value=15.0,
        native_max_value=55.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5019_OUTING_MODE_TARGET_TANK_TEMP,
        message=InFsv5019Message,
        translation_key=SamsungEHSNumberKey.FSV5019_OUTING_MODE_TARGET_TANK_TEMP,
        requires_read=True,
        native_step=1.0,
        native_min_value=30.0,
        native_max_value=70.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5021_DHW_SAVING_TEMP_OFFSET,
        message=InFsv5021,
        translation_key=SamsungEHSNumberKey.FSV5021_DHW_SAVING_TEMP_OFFSET,
        requires_read=True,
        native_step=1.0,
        native_min_value=0.0,
        native_max_value=40.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5023_DHW_SAVING_THERMO_ON_TEMP,
        message=InFsv5023,
        translation_key=SamsungEHSNumberKey.FSV5023_DHW_SAVING_THERMO_ON_TEMP,
        requires_read=True,
        native_step=1.0,
        native_min_value=0.0,
        native_max_value=40.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5082_PV_CONTROL_COOL_TEMP_SHIFT,
        message=InFsv5082,
        translation_key=SamsungEHSNumberKey.FSV5082_PV_CONTROL_COOL_TEMP_SHIFT,
        requires_read=True,
        native_step=0.5,
        native_min_value=0.0,
        native_max_value=5.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5083_PV_CONTROL_HEAT_TEMP_SHIFT,
        message=InFsv5083,
        translation_key=SamsungEHSNumberKey.FSV5083_PV_CONTROL_HEAT_TEMP_SHIFT,
        requires_read=True,
        native_step=0.5,
        native_min_value=0.0,
        native_max_value=5.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5092_SMART_GRID_HEAT_TEMP_SHIFT,
        message=InFsv5092,
        translation_key=SamsungEHSNumberKey.FSV5092_SMART_GRID_HEAT_TEMP_SHIFT,
        requires_read=True,
        native_step=0.5,
        native_min_value=2.0,
        native_max_value=5.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    SamsungEHSNumberEntityDescription(
        key=SamsungEHSNumberKey.FSV5093_SMART_GRID_DHW_TEMP_SHIFT,
        message=InFsv5093,
        translation_key=SamsungEHSNumberKey.FSV5093_SMART_GRID_DHW_TEMP_SHIFT,
        requires_read=True,
        native_step=0.5,
        native_min_value=2.0,
        native_max_value=5.0,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SamsungEhsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Samsung EHS number based on a config entry."""
    for subentry in entry.subentries.values():
        if not subentry.unique_id:
            continue
        if Address.parse(subentry.unique_id).class_id != AddressClass.INDOOR:
            continue
        async_add_entities(
            [
                SamsungEHSNumber(
                    entry.runtime_data.coordinator_for(description),
                    description,
                    subentry,
                )
                for description in NUMBERS
            ],
            config_subentry_id=subentry.subentry_id,
        )


class SamsungEHSNumber(SamsungEhsEntity, NumberEntity):
    """Representation of a Samsung EHS number."""

    entity_description: SamsungEHSNumberEntityDescription

    def __init__(
        self,
        coordinator: SamsungEhsDataUpdateCoordinator,
        description: SamsungEHSNumberEntityDescription,
        subentry: ConfigSubentry,
    ) -> None:
        """Initialize the number."""
        super().__init__(
            coordinator,
            message=description.message,
            key=description.key,
            requires_read=description.requires_read,
            subentry=subentry,
            extra_messages=description.messages,
        )
        self.entity_description = description
        self._attr_mode = NumberMode.BOX

    @property
    def available(self) -> bool:
        """Return if the entity is available."""
        if self.entity_description.available_fn is not None:
            return super().available and self.entity_description.available_fn(self)
        return super().available

    @property
    def native_value(self) -> float | None:
        """Return the current value."""
        if (
            self._message is None
            or self._message.MESSAGE_ID not in self._device.attributes
        ):
            return None
        if self.entity_description.value_fn is not None:
            return self.entity_description.value_fn(self._device)
        value = self._device.attributes[self._message.MESSAGE_ID].VALUE
        if value is None:
            return None
        return float(value)

    async def async_set_native_value(self, value: float) -> None:
        """Set the native value."""
        if self._message is None:
            return
        if self.entity_description.write_fn is not None:
            await self.entity_description.write_fn(self._device, value)
        else:
            await self._device.write_attribute(
                self._message, value=value, mode=DataType.REQUEST
            )
        await self._async_read_back()
