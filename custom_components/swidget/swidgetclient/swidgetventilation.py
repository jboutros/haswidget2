from .device import (
    DeviceType,
    SwidgetDevice
)
from .exceptions import SwidgetException

import logging

log = logging.getLogger(__name__)

class SwidgetVentilation(SwidgetDevice):

    def __init__(self, host, secret_key: str, ssl: bool) -> None:
        super().__init__(host=host, secret_key=secret_key, ssl=ssl)
        self._device_type = "pesna_IB160"

    @property
    def is_on(self) -> bool:
        """Return True if ventilation is on."""
        try:
            return self.assemblies['host'].components["0"].functions["toggle"]["state"] == "on"
        except KeyError:
            return False

    @property
    def speed(self) -> str:
        """Return current fan speed."""
        try:
            return self.assemblies['host'].components["0"].functions["speed"]
        except KeyError:
            return "low"

    @property
    def mode(self) -> str:
        """Return current fan mode."""
        try:
            return self.assemblies['host'].components["0"].functions["mode"]
        except KeyError:
            return "heatExchange"

    @property
    def status(self) -> str:
        """Return current fan status."""
        try:
            return self.assemblies['host'].components["0"].functions["status"]
        except KeyError:
            return "unknown"

    @property
    def boost_mode(self) -> dict:
        """Return current boost mode settings."""
        try:
            return self.assemblies['host'].components["0"].functions["boost"]
        except KeyError:
            return {"mode": "off", "minutes": 0}

    @property
    def duty_cycle(self) -> int:
        """Return current duty cycle in minutes."""
        try:
            return self.assemblies['host'].components["0"].functions["dutyCycle"]["minutes"]
        except KeyError:
            return 0

    @property
    def exhaust_cfm(self) -> int:
        """Return exhaust airflow in CFM."""
        try:
            return self.assemblies['host'].components["0"].functions["exhaust"]["cfm"]
        except KeyError:
            return 0

    @property
    def supply_cfm(self) -> int:
        """Return supply airflow in CFM."""
        try:
            return self.assemblies['host'].components["0"].functions["supply"]["cfm"]
        except KeyError:
            return 0

    @property
    def indoor_temperature(self) -> float:
        """Return indoor temperature."""
        try:
            return self.assemblies['host'].components["0"].functions["indoors"]["temperature"]
        except KeyError:
            return 0.0

    @property
    def indoor_humidity(self) -> float:
        """Return indoor humidity."""
        try:
            return self.assemblies['host'].components["0"].functions["indoors"]["humidity"]
        except KeyError:
            return 0.0

    @property
    def outdoor_temperature(self) -> float:
        """Return outdoor temperature."""
        try:
            return self.assemblies['host'].components["0"].functions["outdoors"]["temperature"]
        except KeyError:
            return 0.0

    @property
    def outdoor_humidity(self) -> float:
        """Return outdoor humidity."""
        try:
            return self.assemblies['host'].components["0"].functions["outdoors"]["humidity"]
        except KeyError:
            return 0.0

    @property
    def filter_status(self) -> dict:
        """Return filter status."""
        try:
            return self.assemblies['host'].components["0"].functions["filter"]
        except KeyError:
            return {"needsReplacement": False, "needsCleaning": False}

    async def turn_on(self):
        """Turn on the ventilation."""
        await self.send_command({
            "host": {
                "components": {
                    "0": {
                        "toggle": {
                            "state": "on"
                        }
                    }
                }
            }
        })

    async def turn_off(self):
        """Turn off the ventilation."""
        await self.send_command({
            "host": {
                "components": {
                    "0": {
                        "toggle": {
                            "state": "off"
                        }
                    }
                }
            }
        })

    async def set_speed(self, speed: str):
        """Set fan speed (low/high)."""
        if speed not in ["low", "high"]:
            raise SwidgetException(f"Invalid speed: {speed}. Must be 'low' or 'high'")

        await self.send_command({
            "host": {
                "components": {
                    "0": {
                        "speed": speed
                    }
                }
            }
        })

    async def set_mode(self, mode: str):
        """Set fan mode."""
        valid_modes = ["heatExchange", "supply", "exhaust", "recirculation"]
        if mode not in valid_modes:
            raise SwidgetException(f"Invalid mode: {mode}. Must be one of {valid_modes}")

        await self.send_command({
            "host": {
                "components": {
                    "0": {
                        "mode": mode
                    }
                }
            }
        })

    async def set_boost(self, mode: str, minutes: int = 0):
        """Set boost mode."""
        valid_modes = ["off", "timer", "on"]
        if mode not in valid_modes:
            raise SwidgetException(f"Invalid boost mode: {mode}. Must be one of {valid_modes}")

        command = {
            "host": {
                "components": {
                    "0": {
                        "boost": {
                            "mode": mode
                        }
                    }
                }
            }
        }

        if mode == "timer" and minutes > 0:
            command["host"]["components"]["0"]["boost"]["minutes"] = minutes

        await self.send_command(command)

    async def set_duty_cycle(self, minutes: int):
        """Set duty cycle in minutes."""
        await self.send_command({
            "host": {
                "components": {
                    "0": {
                        "dutyCycle": {
                            "minutes": minutes
                        }
                    }
                }
            }
        })

    async def clean_filter(self):
        """Mark filter as clean."""
        await self.send_command({
            "host": {
                "components": {
                    "0": {
                        "filter": {
                            "clean": True
                        }
                    }
                }
            }
        })