"""Support for Swidget number entities."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from .swidgetclient.device import SwidgetDevice
from .swidgetclient.swidgetventilation import SwidgetVentilation

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SwidgetDataUpdateCoordinator
from .entity import CoordinatedSwidgetEntity, async_refresh_after

_LOGGER = logging.getLogger(__name__)


@dataclass
class SwidgetNumberEntityDescription(NumberEntityDescription):
    """Describes A Swidget number entity."""

    set_fn: str | None = None
    value_fn: str | None = None


VENTILATION_NUMBERS: tuple[SwidgetNumberEntityDescription, ...] = (
    SwidgetNumberEntityDescription(
        key="duty_cycle",
        name="Duty Cycle",
        native_min_value=0,
        native_max_value=1440,  # 24 hours in minutes
        native_step=1,
        native_unit_of_measurement="min",
        mode=NumberMode.BOX,
        set_fn="set_duty_cycle",
        value_fn="duty_cycle",
    ),
    SwidgetNumberEntityDescription(
        key="boost_duration",
        name="Boost Duration",
        native_min_value=1,
        native_max_value=120,  # 2 hours max
        native_step=1,
        native_unit_of_measurement="min",
        mode=NumberMode.BOX,
        set_fn="set_boost_timer",
        value_fn="boost_minutes",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up number entities."""
    coordinator: SwidgetDataUpdateCoordinator = hass.data[DOMAIN][config_entry.entry_id]
    device = coordinator.device

    entities: list[SwidgetNumber] = []

    if isinstance(device, SwidgetVentilation):
        entities.extend([
            SwidgetNumber(device, coordinator, description)
            for description in VENTILATION_NUMBERS
        ])

    async_add_entities(entities)


class SwidgetNumber(CoordinatedSwidgetEntity, NumberEntity):
    """Representation of a Swidget number entity."""

    entity_description: SwidgetNumberEntityDescription

    def __init__(
        self,
        device: SwidgetVentilation,
        coordinator: SwidgetDataUpdateCoordinator,
        description: SwidgetNumberEntityDescription,
    ) -> None:
        """Initialize the number entity."""
        super().__init__(device, coordinator)
        self.entity_description = description
        self._device: SwidgetVentilation = device
        self._attr_unique_id = f"{self._device.mac}_{description.key}"

    @property
    def name(self) -> str:
        """Return the name of the number entity."""
        return f"{self._device.friendly_name} {self.entity_description.name}"

    @property
    def native_value(self) -> float | None:
        """Return the current value."""
        if self.entity_description.value_fn:
            if self.entity_description.key == "boost_duration":
                # Get boost mode and return minutes if in timer mode
                boost_mode = self._device.boost_mode
                if boost_mode.get("mode") == "timer":
                    return float(boost_mode.get("minutes", 0))
                return 1.0  # Default 1 minute for manual setting

            try:
                value = getattr(self._device, self.entity_description.value_fn)
                return float(value) if value is not None else None
            except (AttributeError, ValueError, TypeError):
                return None
        return None

    @async_refresh_after
    async def async_set_native_value(self, value: float) -> None:
        """Set the value."""
        if self.entity_description.set_fn:
            if self.entity_description.key == "boost_duration":
                # For boost duration, we need to set boost mode to timer with the specified minutes
                await self._device.set_boost("timer", int(value))
            elif self.entity_description.key == "duty_cycle":
                await self._device.set_duty_cycle(int(value))
            else:
                # Generic setter
                set_function = getattr(self._device, self.entity_description.set_fn, None)
                if set_function:
                    await set_function(int(value))