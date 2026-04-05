# BinLight — Setup Guide

A Raspberry Pi Zero 2 W that lights up a NeoPixel Jewel in the correct bin colour every Sunday evening, based on live data from the Liverpool City Council API.

For a full explanation of how the project works, see `binlight_explainer.ipynb`.

---

## What You Need

### Hardware

| Item | Notes |
|------|-------|
| Raspberry Pi Zero 2 W **with headers** (WH) | The "H" suffix means GPIO pins are pre-soldered |
| Adafruit NeoPixel Jewel — 7x RGB | Not RGBW |
| 330Ω resistor | From the resistor pack |
| 3× Male-to-Female (M-F) Dupont wires | From the 120-piece pack — not the F-F or M-M wires |
| Micro-USB power supply (5V, 2A+) | Any phone charger works |
| 32GB microSD card | Class 10 or above |
| **Soldering iron** | A basic one is fine (e.g. Pinecil, Antex) |
| **Solder** | 60/40 rosin core, thin gauge |

> **Note:** The NeoPixel Jewel has bare solder pads — soldering is required to attach the wires. The Pi itself needs no soldering as it comes with headers pre-attached.

---

## Current State of the Code

Before you start, it is worth knowing what is and is not ready:

| Component | Status |
|-----------|--------|
| `api_client.py` — queries Liverpool City Council API | Done |
| `bin_mapper.py` — maps bin types to colours | Done |
| `check_bins.py` — manual API test script | Done |
| `config.json` — configuration file | Done (needs your UPRN) |
| `led_controller.py` — NeoPixel LED control | **Not yet written** |
| `main.py` — full entry point script | **Not yet written** |
| `binlight.service` / `binlight.timer` — automated scheduling | **Not yet written** |

**What you can do right now:** assemble the hardware, boot the Pi, install dependencies, and test that the API returns your bin data correctly.

**What you cannot do yet:** test the LEDs or set up the automated Sunday schedule. That requires the remaining code to be written first.

---

## Step 1 — Solder the NeoPixel Jewel

The Jewel has four labelled pads around its edge. You only need three of them:

- `PWR` (or `5V`) — power
- `GND` — ground
- `IN` (or `DIN`) — data input
- `OUT` — ignore this one (used for chaining multiple Jewels)

Your 120-piece pack contains three wire types: **Male-to-Female (M-F)**, Female-to-Female (F-F), and Male-to-Male (M-M). For this project you need **Male-to-Female wires only** — the male pin end gets soldered into the Jewel's through-holes, and the female connector end pushes onto the Pi's GPIO header pins.

### Power and ground wires (straightforward)

Take two **Male-to-Female** Dupont wires. Push the male pin end of one through the `PWR` hole on the Jewel and solder it in place. Do the same with a second wire through the `GND` hole. The female connector end of each wire will push onto the Pi's GPIO pins later.

### Data wire (includes the resistor)

The 330Ω resistor must sit inline on the data wire to protect the Jewel from signal spikes. The sequence is:

```
Pi GPIO18 pin  ←  Dupont wire (female end)  ←  resistor  ←  Jewel IN pad
```

Take a third **Male-to-Female** Dupont wire. To assemble this:
1. Push the male pin end through the `IN` hole on the Jewel and solder it in place
2. Solder one leg of the 330Ω resistor to the male pin, just above the Jewel
3. Solder the female end of a short length of wire (or a second M-F wire trimmed down) to the other resistor leg — this becomes the end that connects to GPIO18 on the Pi

You should end up with three wires coming off the Jewel, each with a female connector at the free end ready to push onto the Pi's GPIO header.

---

## Step 2 — Wire to the Pi GPIO Header

The Pi Zero 2 W has a 40-pin GPIO header — two rows of 20 pins along the top edge. Use **pinout.xyz** as a visual reference while wiring.

| Jewel pad | Pi pin name | Physical pin number |
|-----------|-------------|---------------------|
| PWR / 5V  | 5V power    | Pin **2** |
| GND       | Ground      | Pin **6** |
| IN (via resistor) | GPIO18 | Pin **12** |

Pins 2 and 6 are adjacent to each other at the end of the header nearest the SD card slot, making them easy to locate. Pin 12 is further along the same row.

Push each female Dupont connector onto the correct pin. They only fit one pin at a time and will clip on with a small amount of resistance.

---

## Step 3 — First Boot

1. Insert the microSD card into the slot on the underside of the Pi
2. Plug in the micro-USB power supply
3. A green LED on the Pi will flicker as it boots — this is normal
4. Wait approximately 60 seconds for the boot process to complete and Wi-Fi to connect

> The SD card should already have Raspberry Pi OS Lite installed with SSH enabled and your Wi-Fi credentials configured. If not, use Raspberry Pi Imager on a computer to flash the card first — enable SSH and set Wi-Fi credentials in the imager settings before writing.

---

## Step 4 — Connect via SSH

From your computer (on the same Wi-Fi network):

```bash
ssh pi@binlight.local
```

If `binlight.local` doesn't resolve, log into your router's admin page to find the Pi's IP address, then connect directly:

```bash
ssh pi@192.168.1.XXX
```

---

## Step 5 — Copy the Code to the Pi

From your laptop (not from inside the SSH session), copy the project folder to the Pi:

```bash
scp -r /Users/alxmrphi/Documents/Code/Github/binlight pi@binlight.local:/home/alxmrphi/binlight
```

To verify it arrived, switch to your SSH session and check:

```bash
ls /home/alxmrphi/binlight
```

You should see all of the following files:

| File | Purpose |
|------|---------|
| `main.py` | Main entry point — queries API and drives LEDs |
| `api_client.py` | Fetches and parses bin collection data from the council API |
| `bin_mapper.py` | Maps bin type integers to colours and descriptions |
| `led_controller.py` | NeoPixel Jewel LED control |
| `check_bins.py` | Manual API test script (no LEDs needed) |
| `test_hardware.py` | Manual LED hardware test script |
| `set_colour.py` | Manually set LEDs to a solid colour for demos |
| `config.json` | All configuration — UPRN, GPIO pin, timings, colours |
| `binlight.service` | systemd service unit |
| `binlight.timer` | systemd timer unit (Sunday 18:00 schedule) |

**Updating individual files** — if you've already copied the project once and only need to push a changed file, copy just that file rather than the whole folder:

```bash
scp /Users/alxmrphi/Documents/Code/Github/binlight/main.py alxmrphi@binlight.local:/home/alxmrphi/binlight/main.py
```

> If you have the project on GitHub you can use `git clone` instead, but `scp` works without needing the repo to be pushed anywhere.

---

## Step 6 — Install Dependencies

Once logged in via SSH:

```bash
sudo apt install python3-pip -y
pip install --break-system-packages requests adafruit-circuitpython-neopixel rpi_ws281x
```

> The `--break-system-packages` flag is needed on Raspberry Pi OS Bookworm (2023 onwards), which blocks pip from installing system-wide by default. It is safe to use on a dedicated device like this.

> The NeoPixel library requires `sudo` to run because it needs direct hardware access to the GPIO PWM interface. Keep this in mind when running any LED-related scripts.

---

## Step 7 — Configure Your UPRN

Your UPRN (Unique Property Reference Number) identifies your property to the council API. Find yours at **findmyaddress.co.uk**, then add it to the config file:

```bash
nano /home/pi/binlight/config.json
```

Replace `YOUR_UPRN_HERE` with your actual UPRN (a number, not a string with letters). Save with `Ctrl+O`, exit with `Ctrl+X`.

```json
{
  "uprn": "38XXXXXXXX",
  ...
}
```

---

## Step 8 — Test the API

Run the API test script to confirm your UPRN is correct and the council API is reachable:

```bash
cd /home/pi/binlight
python check_bins.py
```

A successful result looks like:

```
Querying Liverpool City Council API for UPRN 38XXXXXXXX...
Next collection: Blue bin (Recycling) and Green bin (Garden waste) on Monday 06 April 2026.
```

If it fails:
- **`ERROR: Please set your UPRN`** — UPRN is still the placeholder value; edit `config.json`
- **`ERROR: Could not retrieve bin collection data`** — check Wi-Fi is connected (`iwconfig wlan0`) and try again
- **No upcoming collection found** — UPRN may be wrong, or the API returned no future dates; try increasing `num_dates` in `config.json` to `6`

---

## Step 9 — Test the Hardware

With the NeoPixel Jewel wired up, run the hardware test script to confirm the LEDs and soldering are working correctly:

```bash
cd /home/pi/binlight
sudo python test_hardware.py
```

This runs through the following sequence automatically:

1. Each of the 7 LEDs lights up individually in white for 1 second — lets you identify the physical position of each index on the Jewel
2. All 7 LEDs solid purple for 3 seconds
3. Blue/green split (indices 1–3 blue, 4–6 green, centre alternating) for 6 seconds
4. All LEDs off

**What to look for:**
- All 7 LEDs should respond — if one stays dark, check the soldering on that pad
- The colours should be distinct — purple, then a clear blue/green split
- If nothing lights up at all, check the three wire connections (PWR to Pin 2, GND to Pin 6, data wire to Pin 12)

**Common issues:**
- `RuntimeError: NeoPixel requires root` — you forgot `sudo`
- `ModuleNotFoundError: No module named 'neopixel'` — dependencies not installed; re-run Step 6
- LEDs flash and flicker erratically — check for a solder bridge between pads

---

## Step 10 — Run the Full Script

Once the hardware test passes, run the complete BinLight script:

```bash
sudo python main.py
```

The script will query the API, print what bin is due and what colour it's setting, then illuminate the LEDs. Because `always_on` is set to `true` in `config.json`, it will stay on indefinitely — press `Ctrl+C` to stop it.

---

## Step 11 — Install the Systemd Timer (Scheduled Mode)

When you're ready to switch from always-on demo mode to the automated Sunday evening schedule:

1. Set `"always_on": false` in `config.json`

2. Copy the service and timer files to systemd:
```bash
sudo cp /home/pi/binlight/binlight.service /home/pi/binlight/binlight.timer /etc/systemd/system/
```

3. Enable and start the timer:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now binlight.timer
```

4. Confirm it is scheduled:
```bash
systemctl list-timers --all | grep binlight
```

This will show the next scheduled run time. From this point the Pi requires no further interaction — it will query the API and illuminate the LEDs every Sunday at 18:00 automatically, and turn off at midnight.
