from __future__ import annotations

from typing import Final

from homeassistant.const import Platform

DOMAIN = "swidget"
PLATFORMS: Final = [Platform.BUTTON, Platform.FAN, Platform.LIGHT, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH, Platform.BINARY_SENSOR]
