"""Support for Swidget ventilation fans."""
from __future__ import annotations

from typing import Any
import logging

from .swidgetclient.device import SwidgetDevice
from .swidgetclient.swidgetventilation import SwidgetVentilation

from homeassistant.components.fan import (
    FanEntity,
    FanEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from .const import DOMAIN
from .coordinator import SwidgetDataUpdateCoordinator
from .entity import CoordinatedSwidgetEntity, async_refresh_after

_LOGGER = logging.getLogger(__name__)

ORDERED_NAMED_FAN_SPEEDS = ["low", "high"]

async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up fans."""
    coordinator: SwidgetDataUpdateCoordinator = hass.data[DOMAIN][config_entry.entry_id]
    device = coordinator.device

    if isinstance(device, SwidgetVentilation):
        async_add_entities([SwidgetFan(device, coordinator)])


class SwidgetFan(CoordinatedSwidgetEntity, FanEntity):
    """Representation of a Swidget ventilation fan."""

    def __init__(
        self, device: SwidgetVentilation, coordinator: SwidgetDataUpdateCoordinator
    ) -> None:
        """Initialize the fan."""
        super().__init__(device, coordinator)
        self._device: SwidgetVentilation = device
        self._attr_supported_features = (
            FanEntityFeature.SET_SPEED |
            FanEntityFeature.PRESET_MODE
        )
        self._attr_preset_modes = ["heatExchange", "supply", "exhaust", "recirculation"]
        self._attr_speed_count = len(ORDERED_NAMED_FAN_SPEEDS)

    @property
    def name(self) -> str:
        """Return the name of the fan."""
        return f"{self._device.friendly_name} Fan"

    @property
    def unique_id(self) -> str:
        """Return unique ID for the fan."""
        return f"{self._device.mac}_fan"

    @property
    def is_on(self) -> bool:
        """Return True if the fan is on."""
        return self._device.is_on

    @property
    def percentage(self) -> int | None:
        """Return the current speed percentage."""
        if not self.is_on:
            return 0

        current_speed = self._device.speed
        if current_speed in ORDERED_NAMED_FAN_SPEEDS:
            return ordered_list_item_to_percentage(ORDERED_NAMED_FAN_SPEEDS, current_speed)
        return 0

    @property
    def preset_mode(self) -> str | None:
        """Return the current preset mode."""
        return self._device.mode

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        attributes = {
            "status": self._device.status,
            "exhaust_cfm": self._device.exhaust_cfm,
            "supply_cfm": self._device.supply_cfm,
            "duty_cycle_minutes": self._device.duty_cycle,
            "boost_mode": self._device.boost_mode,
            "filter_needs_replacement": self._device.filter_status.get("needsReplacement", False),
            "filter_needs_cleaning": self._device.filter_status.get("needsCleaning", False),
        }
        return attributes

    @async_refresh_after
    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on the fan."""
        await self._device.turn_on()

        if preset_mode is not None:
            await self._device.set_mode(preset_mode)

        if percentage is not None:
            await self.async_set_percentage(percentage)

    @async_refresh_after
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the fan."""
        await self._device.turn_off()

    @async_refresh_after
    async def async_set_percentage(self, percentage: int) -> None:
        """Set the speed percentage of the fan."""
        if percentage == 0:
            await self.async_turn_off()
            return

        named_speed = percentage_to_ordered_list_item(ORDERED_NAMED_FAN_SPEEDS, percentage)
        await self._device.set_speed(named_speed)

    @async_refresh_after
    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set the preset mode of the fan."""
        await self._device.set_mode(preset_mode)