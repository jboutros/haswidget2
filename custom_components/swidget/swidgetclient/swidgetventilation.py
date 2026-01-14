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
        except (KeyError, TypeError):
            return False

    @property
    def speed(self) -> str:
        """Return current fan speed."""
        try:
            return self.assemblies['host'].components["0"].functions["speed"]
        except (KeyError, TypeError):
            return "low"

    @property
    def mode(self) -> str:
        """Return current fan mode."""
        try:
            return self.assemblies['host'].components["0"].functions["mode"]
        except (KeyError, TypeError):
            return "heatExchange"

    @property
    def status(self) -> str:
        """Return current fan status."""
        try:
            return self.assemblies['host'].components["0"].functions["status"]
        except (KeyError, TypeError):
            return "unknown"

    @property
    def boost_mode(self) -> dict:
        """Return current boost mode settings."""
        try:
            return self.assemblies['host'].components["0"].functions["boost"]
        except (KeyError, TypeError):
            return {"mode": "off", "minutes": 0}

    @property
    def duty_cycle(self) -> int:
        """Return current duty cycle in minutes."""
        try:
            return self.assemblies['host'].components["0"].functions["dutyCycle"]["minutes"]
        except (KeyError, TypeError):
            return 0

    @property
    def exhaust_cfm(self) -> int:
        """Return exhaust airflow in CFM."""
        try:
            return self.assemblies['host'].components["0"].functions["exhaust"]["cfm"]
        except (KeyError, TypeError):
            return 0

    @property
    def supply_cfm(self) -> int:
        """Return supply airflow in CFM."""
        try:
            return self.assemblies['host'].components["0"].functions["supply"]["cfm"]
        except (KeyError, TypeError):
            return 0

    @property
    def indoor_temperature(self) -> float:
        """Return indoor temperature."""
        try:
            return self.assemblies['host'].components["0"].functions["indoors"]["temperature"]
        except (KeyError, TypeError):
            return 0.0

    @property
    def indoor_humidity(self) -> float:
        """Return indoor humidity."""
        try:
            return self.assemblies['host'].components["0"].functions["indoors"]["humidity"]
        except (KeyError, TypeError):
            return 0.0

    @property
    def outdoor_temperature(self) -> float:
        """Return outdoor temperature."""
        try:
            return self.assemblies['host'].components["0"].functions["outdoors"]["temperature"]
        except (KeyError, TypeError):
            return 0.0

    @property
    def outdoor_humidity(self) -> float:
        """Return outdoor humidity."""
        try:
            return self.assemblies['host'].components["0"].functions["outdoors"]["humidity"]
        except (KeyError, TypeError):
            return 0.0

    @property
    def filter_status(self) -> dict:
        """Return filter status."""
        try:
            return self.assemblies['host'].components["0"].functions["filter"]
        except (KeyError, TypeError):
            return {"needsReplacement": False, "needsCleaning": False}

    @property
    def power_status(self) -> dict:
        """Return power consumption data."""
        try:
            return self.assemblies['host'].components["0"].functions["power"]
        except (KeyError, TypeError):
            return {"current": 0.0, "avg": 0.0, "avgOn": 0.0}

    @property
    def current_power(self) -> float:
        """Return current power consumption in watts."""
        return self.power_status.get("current", 0.0)

    @property
    def average_power(self) -> float:
        """Return average power consumption in watts."""
        return self.power_status.get("avg", 0.0)

    @property
    def average_power_on(self) -> float:
        """Return average power consumption when on in watts."""
        return self.power_status.get("avgOn", 0.0)

    @property
    def light_status(self) -> dict:
        """Return light status."""
        try:
            return self.assemblies['host'].components["0"].functions["light"]
        except (KeyError, TypeError):
            return {"on": False}

    @property
    def modules_status(self) -> dict:
        """Return modules status."""
        try:
            return self.assemblies['host'].components["0"].functions["modules"]
        except KeyError:
            return {"condensation": "dormant", "motion": "dormant"}

    # Insert component sensors (air quality)
    @property
    def insert_temperature(self) -> float:
        """Return insert temperature sensor."""
        try:
            return self.assemblies['insert'].components.get("temp", {}).get("temperature", {}).get("now", 0.0)
        except (KeyError, AttributeError):
            return 0.0

    @property
    def insert_humidity(self) -> float:
        """Return insert humidity sensor."""
        try:
            return self.assemblies['insert'].components.get("humi", {}).get("humidity", {}).get("now", 0.0)
        except (KeyError, AttributeError):
            return 0.0

    @property
    def tvoc(self) -> float:
        """Return TVOC sensor value."""
        try:
            return self.assemblies['insert'].components.get("tvoc", {}).get("tvoc", {}).get("now", 0.0)
        except (KeyError, AttributeError):
            return 0.0

    @property
    def eco2(self) -> float:
        """Return eCO2 sensor value."""
        try:
            return self.assemblies['insert'].components.get("eco2", {}).get("eco2", {}).get("now", 0.0)
        except (KeyError, AttributeError):
            return 0.0

    @property
    def iaq(self) -> float:
        """Return IAQ sensor value."""
        try:
            return self.assemblies['insert'].components.get("iaq", {}).get("iaq", {}).get("now", 0.0)
        except (KeyError, AttributeError):
            return 0.0

    @property
    def iaq_grade(self) -> int:
        """Return IAQ grade (1-7)."""
        try:
            return self.assemblies['insert'].components.get("iaq", {}).get("iaq", {}).get("grade", 1)
        except (KeyError, AttributeError):
            return 1

    @property
    def occupied(self) -> dict:
        """Return occupancy status."""
        try:
            return self.assemblies['insert'].components.get("occupied", {}).get("occupied", {"state": False, "secondsInState": 0})
        except (KeyError, AttributeError):
            return {"state": False, "secondsInState": 0}

    # Binary sensor properties
    @property
    def occupied_state(self) -> bool:
        """Return True if occupancy is detected."""
        return self.occupied.get("state", False)

    @property
    def filter_needs_replacement(self) -> bool:
        """Return True if filter needs replacement."""
        return self.filter_status.get("needsReplacement", False)

    @property
    def filter_needs_cleaning(self) -> bool:
        """Return True if filter needs cleaning."""
        return self.filter_status.get("needsCleaning", False)

    @property
    def condensation_triggered(self) -> bool:
        """Return True if condensation module is triggered."""
        return self.modules_status.get("condensation", "dormant") == "triggered"

    @property
    def motion_triggered(self) -> bool:
        """Return True if motion module is triggered."""
        return self.modules_status.get("motion", "dormant") == "triggered"

    @property
    def light_on(self) -> bool:
        """Return True if fan light is on."""
        return self.light_status.get("on", False)

    async def turn_on(self):
        """Turn on the ventilation."""
        await self.send_command(
            assembly="host", component="0", function="toggle", command={"state": "on"}
        )

    async def turn_off(self):
        """Turn off the ventilation."""
        await self.send_command(
            assembly="host", component="0", function="toggle", command={"state": "off"}
        )

    async def set_speed(self, speed: str):
        """Set fan speed (low/high)."""
        if speed not in ["low", "high"]:
            raise SwidgetException(f"Invalid speed: {speed}. Must be 'low' or 'high'")
        await self.send_command(
            assembly="host", component="0", function="speed", command=speed
        )

    async def set_mode(self, mode: str):
        """Set fan mode."""
        valid_modes = ["heatExchange", "supply", "exhaust", "recirculation"]
        if mode not in valid_modes:
            raise SwidgetException(f"Invalid mode: {mode}. Must be one of {valid_modes}")
        await self.send_command(
            assembly="host", component="0", function="mode", command=mode
        )

    async def set_boost(self, mode: str, minutes: int = 0):
        """Set boost mode."""
        valid_modes = ["off", "timer", "on"]
        if mode not in valid_modes:
            raise SwidgetException(f"Invalid boost mode: {mode}. Must be one of {valid_modes}")

        boost_command = {"mode": mode}
        if mode == "timer" and minutes > 0:
            boost_command["minutes"] = minutes

        await self.send_command(
            assembly="host", component="0", function="boost", command=boost_command
        )

    async def set_duty_cycle(self, minutes: int):
        """Set duty cycle in minutes."""
        await self.send_command(
            assembly="host", component="0", function="dutyCycle", command={"minutes": minutes}
        )

    async def clean_filter(self):
        """Mark filter as clean."""
        await self.send_command(
            assembly="host", component="0", function="filter", command={"clean": True}
        )

    async def turn_light_on(self):
        """Turn on the fan light."""
        await self.send_command(
            assembly="host", component="0", function="light", command={"on": True}
        )

    async def turn_light_off(self):
        """Turn off the fan light."""
        await self.send_command(
            assembly="host", component="0", function="light", command={"on": False}
        )