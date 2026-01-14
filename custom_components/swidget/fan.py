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
from homeassistant.helpers import entity_platform
import homeassistant.helpers.config_validation as cv
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)
import voluptuous as vol

from .const import DOMAIN
from .coordinator import SwidgetDataUpdateCoordinator
from .entity import CoordinatedSwidgetEntity, async_refresh_after

_LOGGER = logging.getLogger(__name__)

ORDERED_NAMED_FAN_SPEEDS = ["low", "high"]

# Service schemas
SERVICE_SET_BOOST_MODE = "set_boost_mode"
SERVICE_SET_DUTY_CYCLE = "set_duty_cycle"
SERVICE_TOGGLE_SPEED = "toggle_speed"
SERVICE_CYCLE_MODE = "cycle_mode"

BOOST_MODE_SCHEMA = cv.make_entity_service_schema(
    {
        vol.Required("mode"): vol.In(["off", "timer", "on"]),
        vol.Optional("minutes", default=15): cv.positive_int,
    }
)

DUTY_CYCLE_SCHEMA = cv.make_entity_service_schema(
    {
        vol.Required("minutes"): vol.All(cv.positive_int, vol.Range(min=0, max=1440)),
    }
)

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

        # Register platform services
        platform = entity_platform.async_get_current_platform()

        platform.async_register_entity_service(
            SERVICE_SET_BOOST_MODE,
            BOOST_MODE_SCHEMA,
            "async_set_boost_mode",
        )

        platform.async_register_entity_service(
            SERVICE_SET_DUTY_CYCLE,
            DUTY_CYCLE_SCHEMA,
            "async_set_duty_cycle",
        )

        platform.async_register_entity_service(
            SERVICE_TOGGLE_SPEED,
            {},
            "async_toggle_speed",
        )

        platform.async_register_entity_service(
            SERVICE_CYCLE_MODE,
            {},
            "async_cycle_mode",
        )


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
            FanEntityFeature.PRESET_MODE |
            FanEntityFeature.TURN_ON |
            FanEntityFeature.TURN_OFF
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
        return f"{self._device.mac_address}_fan"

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

    # Service methods
    @async_refresh_after
    async def async_set_boost_mode(self, mode: str, minutes: int = 15) -> None:
        """Set boost mode with optional duration."""
        await self._device.set_boost(mode, minutes)

    @async_refresh_after
    async def async_set_duty_cycle(self, minutes: int) -> None:
        """Set duty cycle in minutes (0-1440)."""
        await self._device.set_duty_cycle(minutes)

    @async_refresh_after
    async def async_toggle_speed(self) -> None:
        """Toggle between low and high speed."""
        current_speed = self._device.speed
        new_speed = "high" if current_speed == "low" else "low"
        await self._device.set_speed(new_speed)

    @async_refresh_after
    async def async_cycle_mode(self) -> None:
        """Cycle through available modes."""
        current_mode = self._device.mode
        modes = self._attr_preset_modes

        try:
            current_index = modes.index(current_mode)
            next_index = (current_index + 1) % len(modes)
            next_mode = modes[next_index]
        except ValueError:
            # If current mode not in list, default to first mode
            next_mode = modes[0]

        await self._device.set_mode(next_mode)