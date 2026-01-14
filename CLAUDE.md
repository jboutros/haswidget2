# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Home Assistant custom integration for Swidget smart devices. It provides support for Swidget switches, dimmers, outlets, lights, sensors, buttons, and cameras through local network communication.

## Development Commands

### Python Environment
- **Setup environment**: `poetry install`
- **Activate environment**: `poetry shell`

### Key Project Structure

- `custom_components/swidget/` - Main integration code
  - `__init__.py` - Integration setup, device discovery, and coordinator initialization
  - `config_flow.py` - Configuration flow handling for device setup via UI
  - `coordinator.py` - Data update coordinator for managing device state
  - `const.py` - Domain constants and platform definitions
  - `manifest.json` - Integration metadata and requirements
  - Platform implementations: `light.py`, `switch.py`, `sensor.py`, `binary_sensor.py`, `button.py`, `camera.py`, `fan.py`, `number.py`
  - `swidgetclient/` - Core device communication library
    - `device.py` - Base device class
    - `discovery.py` - Device discovery via SSDP and network scanning
    - `websocket.py` - WebSocket communication handling
    - Device-specific implementations: `swidgetdimmer.py`, `swidgetoutlet.py`, `swidgetswitch.py`, `swidgetventilation.py`, etc.

## Architecture Notes

### Device Discovery
- Uses SSDP discovery for automatic device detection
- Supports DHCP discovery for network-based detection
- Manual device configuration via config flow
- Discovery runs on startup and every 15 minutes

### Communication
- Primary communication via WebSocket connections for real-time updates
- Fallback to HTTP polling when WebSocket unavailable
- Local network communication only (iot_class: "local_polling")

### Config Flow
- Supports multiple discovery methods (SSDP, DHCP, manual)
- Requires device password for authentication
- Auto-discovery with confirmation step for found devices
- Manual device picker for multi-device scenarios

### Platforms Supported
- `switch` - Basic on/off switches
- `light` - Dimmable lights and smart switches
- `fan` - Ventilation controllers (pesna_IB160)
- `sensor` - Various device sensors including climate and air quality
- `binary_sensor` - Binary state sensors including occupancy and filter alerts
- `number` - Configuration entities for duty cycle and boost duration
- `button` - Device buttons and controls
- `camera` - Camera functionality (if supported by device)

### Ventilation Controller Support (pesna_IB160)
Added comprehensive support for Swidget ventilation controllers including:

#### Fan Controls:
- Speed control (low/high)
- Mode selection (heatExchange, supply, exhaust, recirculation)
- Boost mode with timer functionality
- On/off control
- Duty cycle management

#### Rich Sensor Data:
- **Climate**: Indoor/outdoor temperature and humidity, insert sensors
- **Air Quality**: TVOC, eCO2, IAQ with 1-7 grade scale
- **Airflow**: Supply and exhaust CFM readings
- **Status**: Operational state, filter condition, module status

#### Binary Sensors:
- Occupancy detection with time tracking
- Filter replacement and cleaning alerts
- Condensation and motion module status
- Fan light status

#### Configuration Entities:
- Duty cycle setting (0-1440 minutes)
- Boost duration control (1-120 minutes)

#### Additional Features:
- Built-in fan light control
- Filter management with cleaning acknowledgment
- Real-time WebSocket updates for all sensors

### Key Dependencies
- `ssdp==1.1.1` - Required for device discovery
- `network` dependency for Home Assistant network utilities
- Uses Home Assistant's data update coordinator pattern for efficient polling