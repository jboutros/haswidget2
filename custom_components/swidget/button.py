"""Support for Swidget buttons."""
from __future__ import annotations

import logging

from .swidgetclient.device import SwidgetDevice
from .swidgetclient.swidgetventilation import SwidgetVentilation
from .swidgetclient.exceptions import SwidgetException

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_MAC
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SwidgetDataUpdateCoordinator

from .entity import CoordinatedSwidgetEntity, async_refresh_after

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Swidget buttons based on a config entry."""

    coordinator: SwidgetDataUpdateCoordinator = hass.data[DOMAIN][config_entry.entry_id]
    device = coordinator.device

    entities = [SwidgetIdentifyButton(device, coordinator)]

    # Add ventilation-specific buttons
    if isinstance(device, SwidgetVentilation):
        entities.append(SwidgetBoostButton(device, coordinator))

    async_add_entities(entities)


class SwidgetIdentifyButton(CoordinatedSwidgetEntity, ButtonEntity):
    """Defines an Swidget identify button."""

    def __init__(
        self,
        device: SwidgetDevice,
        coordinator: SwidgetDataUpdateCoordinator,
    ) -> None:
        """Initialize the button entity."""
        super().__init__(device, coordinator)
        self.entity_description = ButtonEntityDescription(
            key="Blink",
            name="Blink",
            icon="mdi:flash",
            entity_category=EntityCategory.CONFIG,
        )
        self._attr_name = "Blink"
        self._attr_unique_id = f"{self.device}_{self.entity_description.key}"

    async def async_press(self) -> None:
        """Identify the device by making it blink."""
        try:
            await self.device.blink()
        except SwidgetException:
            _LOGGER.exception("An error occurred while identifying the Swidget device")


class SwidgetBoostButton(CoordinatedSwidgetEntity, ButtonEntity):
    """Button to toggle boost mode on ventilation devices."""

    def __init__(
        self,
        device: SwidgetVentilation,
        coordinator: SwidgetDataUpdateCoordinator,
    ) -> None:
        """Initialize the boost button entity."""
        super().__init__(device, coordinator)
        self._device: SwidgetVentilation = device
        self.entity_description = ButtonEntityDescription(
            key="boost_toggle",
            name="Boost Toggle",
            icon="mdi:fan-chevron-up",
        )
        self._attr_name = f"{device.friendly_name} Boost Toggle"
        self._attr_unique_id = f"{device.mac_address}_boost_toggle"

    @async_refresh_after
    async def async_press(self) -> None:
        """Toggle boost mode - turns on for 15 min if off, turns off if on."""
        try:
            current_boost = self._device.boost_mode
            if current_boost.get("mode", "off") == "off":
                # Turn on boost for 15 minutes
                await self._device.set_boost("timer", 15)
            else:
                # Turn off boost
                await self._device.set_boost("off")
        except SwidgetException:
            _LOGGER.exception("An error occurred while toggling boost mode")
