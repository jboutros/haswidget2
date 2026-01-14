from __future__ import annotations

import logging
from dataclasses import dataclass

from .swidgetclient.device import SwidgetDevice
from .swidgetclient.swidgetventilation import SwidgetVentilation

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
)
from .coordinator import SwidgetDataUpdateCoordinator
from .entity import CoordinatedSwidgetEntity

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class SwidgetBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describes A Swidget binary sensor entity."""

    emeter_attr: str | None = None

SWIDGET_SENSORS: tuple[SwidgetBinarySensorEntityDescription, ...] = (
    SwidgetBinarySensorEntityDescription(
        key="Motion",
        device_class=BinarySensorDeviceClass.MOTION,
        name="Motion",
        emeter_attr="occupied",
    ),
)

# Ventilation-specific binary sensors
VENTILATION_BINARY_SENSORS: tuple[SwidgetBinarySensorEntityDescription, ...] = (
    SwidgetBinarySensorEntityDescription(
        key="Filter Needs Replacement",
        device_class=BinarySensorDeviceClass.PROBLEM,
        name="Filter Needs Replacement",
        emeter_attr="filter_needs_replacement",
    ),
    SwidgetBinarySensorEntityDescription(
        key="Filter Needs Cleaning",
        device_class=BinarySensorDeviceClass.PROBLEM,
        name="Filter Needs Cleaning",
        emeter_attr="filter_needs_cleaning",
    ),
    SwidgetBinarySensorEntityDescription(
        key="Fan Light",
        device_class=BinarySensorDeviceClass.LIGHT,
        name="Fan Light",
        emeter_attr="light_on",
    ),
)

def async_emeter_from_device(
    device: SwidgetDevice, description: SwidgetBinarySensorEntityDescription
) -> bool | None:
    """Map a sensor key to the device attribute."""
    if attr := description.emeter_attr:
        # For ventilation devices, use direct property access
        if isinstance(device, SwidgetVentilation):
            try:
                val = getattr(device, attr, None)
                if val is None:
                    return None
                return bool(val)
            except (AttributeError, ValueError, TypeError):
                return None

        # For other devices, use realtime_values
        if (val := device.realtime_values.get(attr, None)) is None:
            return None
        if attr == "occupied":
            return bool(val)
        return bool(val)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator: SwidgetDataUpdateCoordinator = hass.data[DOMAIN][config_entry.entry_id]
    entities: list[SwidgetBinarySensor] = []
    parent = coordinator.device

    def _async_sensors_for_device(device: SwidgetDevice) -> list[SwidgetBinarySensor]:
        sensors_to_check = SWIDGET_SENSORS

        # Add ventilation-specific binary sensors for ventilation devices
        if isinstance(device, SwidgetVentilation):
            sensors_to_check = SWIDGET_SENSORS + VENTILATION_BINARY_SENSORS

        return [
            SwidgetBinarySensor(device, coordinator, description)
            for description in sensors_to_check
            if async_emeter_from_device(device, description) is not None
        ]

    entities.extend(_async_sensors_for_device(parent))

    async_add_entities(entities)


class SwidgetBinarySensor(CoordinatedSwidgetEntity, BinarySensorEntity):
    """Representation of a Swidget binary sensor"""

    entity_description: SwidgetBinarySensorEntityDescription

    def __init__(
        self,
        device: SwidgetDevice,
        coordinator: SwidgetDataUpdateCoordinator,
        description: SwidgetBinarySensorEntityDescription,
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
    def is_on(self) -> bool | None:
        """Return the binary sensor state."""
        return async_emeter_from_device(self.device, self.entity_description)
