# BinLight
## Raspberry Pi Bin Collection Indicator
### Product Requirements Document
**Version 2.0 — March 2026**
*For use with Claude Code*

---

## Table of Contents

1. [Overview](#1-overview)
2. [Data Source: Liverpool City Council API](#2-data-source-liverpool-city-council-api)
3. [Hardware Requirements](#3-hardware-requirements)
4. [Software Architecture](#4-software-architecture)
5. [Functional Requirements](#5-functional-requirements)
6. [Setup and Deployment](#6-setup-and-deployment)
7. [Testing Requirements](#7-testing-requirements)
8. [Future Enhancements (v2+)](#8-future-enhancements-v2)
- [Appendix A: Useful References](#appendix-a-useful-references)
- [Appendix B: Confirmed API Response Format](#appendix-b-confirmed-api-response-format)
- [Appendix C: Example API Test Script](#appendix-c-example-api-test-script)

---

## 1. Overview

BinLight is a Raspberry Pi project that automatically queries the Liverpool City Council bin collection API and illuminates a 7-LED NeoPixel Jewel in the correct colour(s) on Sunday evenings to remind you which bin(s) to put out for Monday morning collection.

### 1.1 Problem Statement

Liverpool residents must remember which of three bins to present each week. The council provides this information online, but there is no ambient, at-a-glance physical reminder. BinLight solves this by turning the data into a coloured light display using a NeoPixel Jewel with 7 individually addressable LEDs.

### 1.2 Goals

- Query Liverpool City Council bin collection data programmatically via their public API
- Determine which bin type(s) are due for the next collection day (Monday)
- Illuminate a 7-LED NeoPixel Jewel in the corresponding bin colour(s) every Sunday evening from 18:00 to 00:00
- Display split colours when multiple bin types share the same collection day (blue and green bins are always collected together)
- Run autonomously on a Raspberry Pi with zero manual intervention after initial setup

### 1.3 Non-Goals (v1)

- Web dashboard or mobile app
- Push notifications (email, Telegram, etc.)
- Multi-household or multi-council support
- Holiday schedule override logic beyond what the API provides

---

## 2. Data Source: Liverpool City Council API

### 2.1 API Endpoint

The council exposes a public REST API that returns upcoming bin collection dates for a given property.

| Field | Detail |
|-------|--------|
| Base URL | `https://api.liverpool.gov.uk` |
| Endpoint | `GET /api/Bins/{UPRN}/{NumberOfDates}` |
| Authentication | None required (public endpoint) |
| Response format | JSON (request via `Accept: application/json` header) |
| Rate limiting | Unknown — query once daily to be safe |

### 2.2 Confirmed Response Schema

The API returns a JSON array of bin collection objects. The following schema has been confirmed by a live API call:

| Field | Type | Description |
|-------|------|-------------|
| `Type` | Integer | Bin type identifier: 1, 2, or 3 (see mapping below) |
| `Date` | ISO 8601 datetime | Scheduled collection date (time portion is always `T00:00:00`) |
| `CalendarNumber` | Integer | Internal calendar zone reference number |

> **Important:** The `Type` field is an integer, not a string. Early API documentation suggested string values, but live testing confirms integer values are returned.

### 2.3 Bin Type Mapping (Confirmed)

The following mapping has been determined from live API responses by observing which types share collection dates. In Liverpool, the blue recycling bin and green garden waste bin are always collected on the same week, alternating fortnightly with the purple general waste bin.

| API Type | Physical Bin | LED Colour (RGB) | Collection Pattern |
|----------|-------------|------------------|-------------------|
| `1` | Purple bin (general waste) | `(128, 0, 128)` | Collected alone on its own week |
| `2` | Blue bin (recycling) | `(0, 0, 255)` | Collected alongside Type 3 (green) |
| `3` | Green bin (garden waste) | `(0, 255, 0)` | Collected alongside Type 2 (blue) |

### 2.4 Collection Day Pattern

The API data confirms a clear alternating fortnightly pattern:

- **Week A:** Type 1 only (purple bin, general waste)
- **Week B:** Types 2 and 3 together (blue recycling + green garden waste)

This alternating pattern is consistent across all returned dates. The code must handle the dual-bin scenario where two types share the same collection date, as this is the normal case every other week rather than an edge case.

### 2.5 UPRN Lookup

Each property is identified by a Unique Property Reference Number (UPRN). You need to find yours once during setup:

1. Visit https://www.findmyaddress.co.uk/search and search for your address
2. Alternatively, query the council's address lookup: `https://liverpool.gov.uk/Address/GetAddressesByPostcode/?postcode=YOUR_POSTCODE`
3. Note the UPRN and store it in the project configuration file

---

## 3. Hardware Requirements

### 3.1 Shopping List

All components can be purchased from The Pi Hut (thepihut.com) in a single order.

| Component | Product | Approx. Cost |
|-----------|---------|-------------|
| Raspberry Pi | Raspberry Pi Zero 2 W with pre-soldered header (WH) | £15–20 |
| Power supply | Any micro-USB 5V 2.5A mains adapter (e.g. phone charger) | £8 |
| microSD card | 32GB Class 10 (e.g. SanDisk Ultra) | £6–8 |
| NeoPixel LEDs | Adafruit NeoPixel Jewel — 7 x 5050 RGB (not RGBW) | £5.80 |
| Jumper wires | 120-piece jumper bumper pack (female/female needed) | £6 |
| Resistor | 330Ω resistor pack (1/4W metal film) | £1 |
| Soldering iron | Basic temperature-controlled iron (e.g. Pinecil, Antex) | £15–25 |
| Solder | 60/40 rosin core, thin gauge | £3–5 |

**Total estimated cost:** £55–75 (or £45–60 if you already have a micro-USB charger and SD card).

> **Note:** A 1000µF capacitor for power smoothing is optional and not needed for just 7 LEDs. Add one later only if you observe any flickering.

### 3.2 Product Links (The Pi Hut)

- Pi Zero 2 W (select "with header" option): https://thepihut.com/products/raspberry-pi-zero-2
- Pi Zero 2 Starter Kit (Pi + power supply + case + SD card): https://thepihut.com/products/raspberry-pi-zero-2-starter-kit
- NeoPixel Jewel 7x RGB: https://thepihut.com/products/adafruit-neopixel-jewel-7-x-5050-rgb-led-with-integrated-drivers
- Jumper wires (120-piece pack): https://thepihut.com/products/thepihuts-jumper-bumper-pack-120pcs-dupont-wire
- 330Ω resistor pack: https://thepihut.com/products/resistor-packs (select 330Ω from dropdown)

### 3.3 Why Pi Zero 2 WH

The Pi Zero 2 WH is the ideal choice for this project. It has built-in Wi-Fi for API calls, draws minimal power (can run 24/7 for roughly £3–5 per year in electricity), has GPIO pins pre-soldered (the "H" suffix means headers are included so no soldering is required on the Pi itself), and costs significantly less than a Pi 4 or 5. It is more than powerful enough for a scheduled API query and LED control.

> **Note:** The NeoPixel Jewel has bare solder pads and does require soldering to attach the jumper wires. A basic soldering iron and solder are needed — see the shopping list above.

### 3.4 Power Supply

The Pi Zero 2 WH uses a micro-USB port for power. Any standard micro-USB phone charger rated at 5V and at least 2A will work — it does not need to be a Pi-branded adapter. Avoid ultra-thin cheap cables as they can cause voltage drop which makes the Pi unstable.

Battery power is not practical for this project. The Pi needs to be always-on (or at least awake every Sunday to connect to Wi-Fi and query the API), and even a 10,000mAh power bank would only last 3–5 days. Many power banks also auto-shut-off when draw is too low, which the Pi Zero's idle current can trigger. Mains power via micro-USB is the recommended approach.

### 3.5 Alternative Pi Models

Other Pi models will also work if you already own one or prefer a different option. The key requirements are: built-in Wi-Fi and at least one GPIO pin.

| Model | Power Connector | Notes |
|-------|----------------|-------|
| Pi Zero 2 WH (recommended) | Micro-USB | Cheapest option with Wi-Fi, pre-soldered headers |
| Pi Zero W / WH (original) | Micro-USB | Slower but perfectly adequate for this project |
| Pi 3B / 3B+ | Micro-USB | Overkill but works if you have one spare |
| Pi 4B | USB-C | First Pi with USB-C, works well but overpowered |
| Pi 5 | USB-C | Most expensive option, massively overpowered |

> **Avoid:** The original Pi Zero (no W suffix) and Pi 1/2 have no built-in Wi-Fi. The Pi Pico/Pico W are microcontrollers, not full Linux computers, and would require a substantially different codebase.

### 3.6 Wiring Diagram

The NeoPixel Jewel requires just three connections to the Pi:

| NeoPixel Pin | Pi GPIO Pin | Notes |
|-------------|-------------|-------|
| VCC (5V) | Pin 2 (5V power) | Powers all 7 LEDs |
| GND | Pin 6 (Ground) | Common ground |
| DIN (Data In) | GPIO18 (Pin 12) | Via 330Ω resistor for signal protection |

Place the 330Ω resistor inline on the data wire between GPIO18 and the NeoPixel DIN pin. This protects the NeoPixel's data input from signal spikes when the Pi boots or the script starts.

---

## 4. Software Architecture

### 4.1 Technology Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.11+ |
| OS | Raspberry Pi OS Lite (64-bit, headless) |
| HTTP client | `requests` library |
| LED control | `adafruit-circuitpython-neopixel` (rpi_ws281x backend) |
| Scheduling | systemd timer (preferred) or cron |
| Configuration | `config.json` file in project root |

### 4.2 Project Structure

```
binlight/
  config.json        — UPRN, GPIO pin, schedule, colour mappings
  binlight.py        — Main entry point script
  api_client.py      — Liverpool Council API query logic
  led_controller.py  — NeoPixel Jewel LED control abstraction (7 LEDs)
  bin_mapper.py      — Maps API integer type codes to LED colours and Jewel layout
  requirements.txt   — Python dependencies
  binlight.service   — systemd service unit file
  binlight.timer     — systemd timer unit file
  test_hardware.py   — Manual LED test script
  README.md          — Setup and usage instructions
```

### 4.3 Configuration File (`config.json`)

All user-specific values should live in a single config file. This keeps the code generic and avoids hardcoding.

| Key | Description |
|-----|-------------|
| `uprn` | Your property's UPRN (string) |
| `gpio_pin` | GPIO pin number for NeoPixel data (default: `18`) |
| `num_leds` | Number of NeoPixel LEDs (default: `7`) |
| `brightness` | LED brightness 0.0–1.0 (default: `0.5`) |
| `light_on_time` | Time to turn on the LED, 24h format (default: `"18:00"`) |
| `light_off_time` | Time to turn off the LED, 24h format (default: `"00:00"`) |
| `api_base_url` | Base URL for the council API |
| `num_dates` | Number of collection dates to request (default: `3`) |
| `colour_map` | Object mapping API integer type codes to RGB tuples |

**Example `config.json`:**

```json
{
  "uprn": "38XXXXXXXX",
  "gpio_pin": 18,
  "num_leds": 7,
  "brightness": 0.5,
  "light_on_time": "18:00",
  "light_off_time": "00:00",
  "api_base_url": "https://api.liverpool.gov.uk",
  "num_dates": 3,
  "colour_map": {
    "1": [128, 0, 128],
    "2": [0, 0, 255],
    "3": [0, 255, 0]
  }
}
```

---

## 5. Functional Requirements

### 5.1 Core Logic Flow

The main script (`binlight.py`) should execute the following steps when triggered:

1. Load configuration from `config.json`
2. Call the Liverpool City Council API: `GET /api/Bins/{UPRN}/{num_dates}`
3. Parse the JSON response into a list of bin collection records
4. Filter for the next upcoming collection date (i.e. tomorrow, Monday)
5. Collect all bin types due on that date (there may be 1 or 2 types)
6. Look up each bin type integer in the colour map to get the RGB value(s)
7. Set the NeoPixel Jewel LEDs according to the layout rules (see section 5.4)
8. Hold the LEDs on until the configured off time (00:00 by default)
9. Turn all LEDs off and exit cleanly

### 5.2 Scheduling

The script should be triggered every Sunday evening by a systemd timer. The timer should activate at the configured `light_on_time` (default 18:00). The systemd service unit should run `binlight.py`, which will keep the LEDs illuminated until the off time, then exit.

An alternative simpler approach: the systemd timer fires at 18:00 on Sundays and runs a script that turns the LEDs on. A second timer fires at 00:00 on Mondays and runs a script that turns the LEDs off.

### 5.3 API Query Behaviour

- Request JSON by setting the `Accept: application/json` header
- Request 3 upcoming dates (configurable via `num_dates`)
- Timeout after 10 seconds on API calls
- If the API returns an error or is unreachable, log the error and flash all 7 LEDs white 3 times as a visual error indicator, then exit
- If no collection is found for the expected date, log a warning and keep all LEDs off

### 5.4 NeoPixel Jewel LED Layout

The NeoPixel Jewel has 7 LEDs: index 0 is the centre LED, and indices 1–6 form the outer ring. The code should use this layout to display bin colours as follows:

#### 5.4.1 Single Bin Day (Purple Week)

When only Type 1 (purple/general waste) is due:
- All 7 LEDs set to purple `(128, 0, 128)`
- Solid colour, no animation

#### 5.4.2 Dual Bin Day (Blue + Green Week)

When Types 2 and 3 (blue recycling + green garden waste) are both due:
- 3 LEDs on one side of the outer ring set to blue `(0, 0, 255)`: indices 1, 2, 3
- 3 LEDs on the opposite side of the outer ring set to green `(0, 255, 0)`: indices 4, 5, 6
- Centre LED (index 0) alternates between blue and green every 3 seconds

> **Note:** The physical position of indices 1–6 on the Jewel PCB is fixed. During initial hardware setup, orient the Jewel in its enclosure so the blue/green split looks visually balanced. The `test_hardware.py` script should light each index sequentially to help identify the physical layout.

#### 5.4.3 LED Behaviour Summary

| State | LED Behaviour (7 LEDs) |
|-------|----------------------|
| Purple bin due (Type 1) | All 7 LEDs solid purple `(128, 0, 128)` |
| Blue + green bins due (Types 2 & 3) | 3 LEDs blue, 3 LEDs green, centre alternates |
| API error | All 7 LEDs flash white 3 times, then off |
| No collection found | All LEDs remain off |
| Outside schedule (not Sunday 18:00–00:00) | All LEDs off |

---

## 6. Setup and Deployment

### 6.1 Pi Initial Setup

1. Flash Raspberry Pi OS Lite (64-bit) to the microSD card using Raspberry Pi Imager
2. Enable SSH and configure Wi-Fi during the imaging process
3. Boot the Pi, connect via SSH
4. Run `sudo apt update && sudo apt upgrade`
5. Install Python dependencies: `pip install requests adafruit-circuitpython-neopixel rpi_ws281x`

### 6.2 Hardware Assembly

- Connect the NeoPixel Jewel to the Pi using 3 female-to-female jumper wires: VCC to Pin 2 (5V), GND to Pin 6, DIN to GPIO18 (Pin 12) via the 330Ω resistor
- The Pi Zero 2 WH has pre-soldered headers, so jumper wires push straight on — no soldering required
- If the NeoPixel Jewel has bare solder pads (no pins), you will need to solder short header pins onto the VCC, GND, and DIN pads before connecting jumper wires

### 6.3 Software Deployment

1. Clone or copy the `binlight` project to `/home/pi/binlight/`
2. Edit `config.json` with your UPRN (found during UPRN lookup step)
3. Test the API query manually: `python api_client.py` (should print upcoming collections with integer Type values)
4. Test the LED hardware: `sudo python test_hardware.py` (should cycle through purple on all 7, then blue/green split)
5. Run the full script manually: `sudo python binlight.py`
6. Install systemd timer: `sudo cp binlight.service binlight.timer /etc/systemd/system/`
7. Enable the timer: `sudo systemctl enable --now binlight.timer`

### 6.4 Permissions Note

The NeoPixel library requires root access to control the GPIO PWM hardware. The systemd service should run as root, or alternatively, the user can be added to the `gpio` group and the script can use the SPI interface (GPIO10) instead of PWM.

---

## 7. Testing Requirements

Each module should be independently testable.

### 7.1 Unit Tests

- `api_client.py`: Mock API responses and verify correct parsing of integer `Type` values and dates
- `bin_mapper.py`: Verify all three integer type codes (1, 2, 3) map to the correct RGB values
- `bin_mapper.py`: Verify unknown integer type codes are handled gracefully (logged, not crashed)
- Core logic: Verify correct bin(s) are selected when multiple dates are returned
- Core logic: Verify dual-bin detection — when Types 2 and 3 share the same date, both are returned
- Core logic: Verify behaviour when API returns empty results
- `led_controller.py`: Verify Jewel layout logic — all 7 purple for Type 1, split 3+3+centre for Types 2 & 3

### 7.2 Integration Tests

- Make a real API call with the configured UPRN and confirm a valid JSON response with integer Type values
- Confirm all 7 LEDs illuminate in solid purple (manual verification)
- Confirm 3+3 blue/green split with alternating centre LED (manual verification)
- Confirm the systemd timer triggers at the correct time on Sunday

### 7.3 Manual Test Script (`test_hardware.py`)

Include a `test_hardware.py` script that performs the following sequence to verify wiring and LED layout:

1. Light each LED individually (indices 0–6) in white for 1 second each, to identify physical positions
2. Display all 7 LEDs in solid purple for 3 seconds
3. Display the blue/green split (3 blue, 3 green, centre alternating) for 6 seconds
4. Turn all LEDs off

---

## 8. Future Enhancements (v2+)

The following are explicitly out of scope for v1 but are natural extensions:

- Push notifications via Telegram bot or email when the light turns on
- Simple local web dashboard showing the upcoming schedule
- Fallback data caching: store last known schedule in case API is temporarily down
- Over-the-air config updates via a simple web endpoint on the Pi
- Support for other UK councils (the UKBinCollectionData project covers 100+ councils)
- Brightness scheduling: dim the LEDs after a certain hour (e.g. 50% brightness after 22:00)

---

## Appendix A: Useful References

- Liverpool City Council API: https://api.liverpool.gov.uk/Help
- UPRN Finder: https://www.findmyaddress.co.uk/search
- Council address lookup: `https://liverpool.gov.uk/Address/GetAddressesByPostcode/?postcode=YOUR_POSTCODE`
- Adafruit NeoPixel Python library: https://github.com/adafruit/Adafruit_CircuitPython_NeoPixel
- UKBinCollectionData (community project): https://github.com/robbrad/UKBinCollectionData
- Home Assistant waste collection integration: https://github.com/mampfes/hacs_waste_collection_schedule
- The Pi Hut (UK parts supplier): https://thepihut.com

---

## Appendix B: Confirmed API Response Format

The following is a confirmed live API response (March 2026). Note that the `Type` field is an integer, not a string:

```json
[
  {
    "Date": "2026-03-30T00:00:00",
    "Type": 1,
    "CalendarNumber": 6
  },
  {
    "Date": "2026-04-06T00:00:00",
    "Type": 2,
    "CalendarNumber": 6
  },
  {
    "Date": "2026-04-06T00:00:00",
    "Type": 3,
    "CalendarNumber": 6
  }
]
```

Key observations from the live data:
- `Type` is an integer (1, 2, or 3)
- Types 2 and 3 always share the same `Date` value, confirming they are collected on the same day
- Type 1 always appears on a different date from Types 2 and 3
- The time portion of `Date` is always `T00:00:00` and can be ignored

---

## Appendix C: Example API Test Script

Use this script to test the API with your UPRN during initial setup:

```python
import requests

UPRN = "38XXXXXXXX"  # Replace with your UPRN
url = f"https://api.liverpool.gov.uk/api/Bins/{UPRN}/3"
headers = {"Accept": "application/json"}
response = requests.get(url, headers=headers, timeout=10)
data = response.json()

for entry in data:
    print(f"Date: {entry['Date']}, Type: {entry['Type']}")
```

You can also test this via Postman: set the method to GET, paste the URL above (with your UPRN), add a single header (`Accept: application/json`), and send. No authentication is required.
