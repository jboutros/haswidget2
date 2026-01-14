from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import cast

from .swidgetclient.device import SwidgetDevice
from .swidgetclient.swidgetventilation import SwidgetVentilation

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfPower,
    UnitOfTemperature,
    UnitOfPressure,
    CONCENTRATION_MICROGRAMS_PER_CUBIC_METER,
    CONCENTRATION_PARTS_PER_BILLION,
    CONCENTRATION_PARTS_PER_MILLION,
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
)
from .coordinator import SwidgetDataUpdateCoordinator
from .entity import CoordinatedSwidgetEntity

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class SwidgetSensorEntityDescription(SensorEntityDescription):
    """Describes A Swidget sensor entity."""

    emeter_attr: str | None = None
    precision: int | None = None

SWIDGET_SENSORS: tuple[SwidgetSensorEntityDescription, ...] = (
    SwidgetSensorEntityDescription(
        key="Power 0",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        name="Plug 0 Current Consumption",
        emeter_attr="power_0",
        precision=1,
    ),
    SwidgetSensorEntityDescription(
        key="Power 1",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        name="Plug 1 Current Consumption",
        emeter_attr="power_1",
        precision=1,
    ),
    SwidgetSensorEntityDescription(
        key="Temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        name="Temperature",
        emeter_attr="temperature",
        precision=1,
    ),
    SwidgetSensorEntityDescription(
        key="Humidity",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        name="Humidity",
        emeter_attr="humidity",
        precision=0,
    ),
    SwidgetSensorEntityDescription(
        key="Signal Strength",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        entity_category = EntityCategory.DIAGNOSTIC,
        name="Signal Strength",
        emeter_attr="rssi",
    ),
)

# Ventilation-specific sensors
VENTILATION_SENSORS: tuple[SwidgetSensorEntityDescription, ...] = (
    # Climate sensors (host)
    SwidgetSensorEntityDescription(
        key="Indoor Temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        name="Indoor Temperature",
        emeter_attr="indoor_temperature",
        precision=1,
    ),
    SwidgetSensorEntityDescription(
        key="Indoor Humidity",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        name="Indoor Humidity",
        emeter_attr="indoor_humidity",
        precision=1,
    ),
    SwidgetSensorEntityDescription(
        key="Outdoor Temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        name="Outdoor Temperature",
        emeter_attr="outdoor_temperature",
        precision=1,
    ),
    SwidgetSensorEntityDescription(
        key="Outdoor Humidity",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        name="Outdoor Humidity",
        emeter_attr="outdoor_humidity",
        precision=1,
    ),
    # Airflow sensors
    SwidgetSensorEntityDescription(
        key="Exhaust CFM",
        native_unit_of_measurement="CFM",
        state_class=SensorStateClass.MEASUREMENT,
        name="Exhaust Airflow",
        emeter_attr="exhaust_cfm",
        precision=0,
    ),
    SwidgetSensorEntityDescription(
        key="Supply CFM",
        native_unit_of_measurement="CFM",
        state_class=SensorStateClass.MEASUREMENT,
        name="Supply Airflow",
        emeter_attr="supply_cfm",
        precision=0,
    ),
    # Power sensors
    SwidgetSensorEntityDescription(
        key="Current Power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        name="Current Power",
        emeter_attr="current_power",
        precision=1,
    ),
    SwidgetSensorEntityDescription(
        key="Average Power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        name="Average Power",
        emeter_attr="average_power",
        precision=1,
    ),
    SwidgetSensorEntityDescription(
        key="Average Power On",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        name="Average Power When On",
        emeter_attr="average_power_on",
        precision=1,
    ),
    # Status sensors
    SwidgetSensorEntityDescription(
        key="Fan Status",
        name="Fan Status",
        emeter_attr="status",
    ),
    SwidgetSensorEntityDescription(
        key="Duty Cycle",
        native_unit_of_measurement="min",
        state_class=SensorStateClass.MEASUREMENT,
        name="Duty Cycle",
        emeter_attr="duty_cycle",
        precision=0,
    ),
)

def async_emeter_from_device(
    device: SwidgetDevice, description: SwidgetSensorEntityDescription
) -> float | str | None:
    """Map a sensor key to the device attribute."""
    if attr := description.emeter_attr:
        # For ventilation devices, use direct property access
        if isinstance(device, SwidgetVentilation):
            try:
                val = getattr(device, attr, None)
                if val is None:
                    return None
                if attr == "occupied":
                    if val.get("state", False):
                        return "is_motion"
                    return "is_no_motion"
                if attr == "status":
                    return str(val)
                if description.precision is not None:
                    return round(cast(float, val), description.precision)
                else:
                    return val if isinstance(val, (int, float, str)) else str(val)
            except (AttributeError, ValueError, TypeError):
                return None

        # For other devices, use realtime_values
        if (val := device.realtime_values.get(attr, None)) is None:
            return None
        if attr == "occupied":
            if val is True:
                return "is_motion"
            return "is_no_motion"
        if description.precision is not None:
            return round(cast(float, val), description.precision)
        else:
            return val
    return None


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator: SwidgetDataUpdateCoordinator = hass.data[DOMAIN][config_entry.entry_id]
    entities: list[SwidgetSensor] = []
    parent = coordinator.device

    def _async_sensors_for_device(device: SwidgetDevice) -> list[SwidgetSensor]:
        sensors_to_check = SWIDGET_SENSORS

        # Add ventilation-specific sensors for ventilation devices
        if isinstance(device, SwidgetVentilation):
            sensors_to_check = SWIDGET_SENSORS + VENTILATION_SENSORS

        return [
            SwidgetSensor(device, coordinator, description)
            for description in sensors_to_check
            if async_emeter_from_device(device, description) is not None
        ]

    entities.extend(_async_sensors_for_device(parent))

    async_add_entities(entities)


class SwidgetSensor(CoordinatedSwidgetEntity, SensorEntity):
    """Representation of a Swidget sensor"""

    entity_description: SwidgetSensorEntityDescription

    def __init__(
        self,
        device: SwidgetDevice,
        coordinator: SwidgetDataUpdateCoordinator,
        description: SwidgetSensorEntityDescription,
    ) -> None:
        """Initialize the switch."""
        super().__init__(device, coordinator)
        self.entity_description = description
        self._attr_unique_id = (
            f"{self.device}_{self.entity_description.key}"
        )

    @property
    def name(self) -> str:
        """Return the name of the Smart Plug.

        Overridden to include the description.
        """
        return f"{self.entity_description.name}"

    @property
    def native_value(self) -> float | None:
        """Return the sensors state."""
        return async_emeter_from_device(self.device, self.entity_description)
