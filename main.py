#!/usr/bin/env python3
"""
main.py — BinLight entry point.

Two operating modes, controlled by 'always_on' in config.json:

  always_on: true  — LEDs stay on permanently. The API is re-checked every
                     hour. After collection_cutoff_time on collection day,
                     the display automatically switches ahead to the next
                     upcoming collection.

  always_on: false — LEDs activate at light_on_time on Sundays and turn off
                     at light_off_time. Intended to be triggered by the
                     systemd timer.

Both modes require sudo for NeoPixel GPIO/PWM hardware access:
    sudo python main.py
"""
import time
from datetime import date, datetime, timedelta
from datetime import time as dtime

from api_client import get_next_collections, load_config
from bin_mapper import get_bin_info
from led_controller import LedController

_RECHECK_INTERVAL = 3600  # seconds between API re-queries in always-on mode


def _parse_time(time_str: str) -> dtime:
    h, m = map(int, time_str.split(":"))
    return dtime(h, m)


def _build_off_datetime(off_time_str: str) -> datetime:
    """
    Return an absolute datetime for the configured off time.

    Handles midnight ("00:00") by scheduling for tomorrow when the off time
    has already passed today.
    """
    off_time = _parse_time(off_time_str)
    off_dt = datetime.combine(date.today(), off_time)
    if off_dt <= datetime.now():
        off_dt += timedelta(days=1)
    return off_dt


def _set_display(led: LedController, types: list[int]) -> bool:
    """
    Set the LED display for the given bin types.

    Sets the ring colours but does not start the centre-LED alternation loop —
    that is handled by the caller. Returns True on success, False if the types
    are unrecognised (in which case the error flash has already been triggered).
    """
    if len(types) == 1:
        info = get_bin_info(types[0])
        if info is None:
            print(f"ERROR: Unknown bin type {types[0]} returned by API.")
            led.flash_error()
            return False
        print(f"Setting LEDs to {info['colour_name']} ({info['name']}).")
        led.set_solid(info["colour_rgb"])
        return True

    if sorted(types) == [2, 3]:
        blue_info = get_bin_info(2)
        green_info = get_bin_info(3)
        print(f"Setting LEDs to blue/green split ({blue_info['name']} + {green_info['name']}).")
        led.set_ring_split(blue_info["colour_rgb"], green_info["colour_rgb"])
        return True

    print(f"ERROR: Unexpected bin type combination returned by API: {types}.")
    led.flash_error()
    return False


def run_scheduled(config: dict, led: LedController) -> None:
    """
    Scheduled mode: illuminate LEDs from light_on_time until light_off_time.

    Intended to be triggered by the systemd timer every Sunday at 18:00.
    """
    cutoff = _parse_time(config["collection_cutoff_time"])

    try:
        next_date, types = get_next_collections(
            config["uprn"], config["num_dates"], config["api_base_url"],
            collection_cutoff_time=cutoff,
        )
    except Exception as e:
        print(f"ERROR: Could not retrieve bin collection data.\n{e}")
        led.flash_error()
        return

    if not types:
        print("No upcoming bin collection found. LEDs will remain off.")
        return

    print(f"Next collection on {next_date}: bin type(s) {types}.")
    if not _set_display(led, types):
        return

    off_dt = _build_off_datetime(config["light_off_time"])

    if sorted(types) == [2, 3]:
        blue_info = get_bin_info(2)
        green_info = get_bin_info(3)
        centre_toggle = True
        while datetime.now() < off_dt:
            led.set_centre(blue_info["colour_rgb"] if centre_toggle else green_info["colour_rgb"])
            centre_toggle = not centre_toggle
            time.sleep(3)
    else:
        while datetime.now() < off_dt:
            time.sleep(3)

    led.turn_off()
    print("LEDs off. Exiting.")


def run_always_on(config: dict, led: LedController) -> None:
    """
    Always-on mode: LEDs stay on permanently, re-checking the API every hour.

    After collection_cutoff_time on collection day the display automatically
    switches ahead to the next upcoming collection.
    """
    cutoff = _parse_time(config["collection_cutoff_time"])
    current_types: list[int] = []
    centre_toggle = True
    last_query = datetime.min

    while True:
        now = datetime.now()

        # Re-query the API once per hour (or immediately on first run)
        if (now - last_query).total_seconds() >= _RECHECK_INTERVAL:
            try:
                next_date, types = get_next_collections(
                    config["uprn"], config["num_dates"], config["api_base_url"],
                    collection_cutoff_time=cutoff,
                )
                last_query = now
            except Exception as e:
                print(f"ERROR: Could not retrieve bin collection data.\n{e}")
                led.flash_error()
                time.sleep(60)
                continue

            if not types:
                print("No upcoming bin collection found. LEDs off.")
                led.turn_off()
                current_types = []
            elif sorted(types) != sorted(current_types):
                print(f"Collection updated: bin type(s) {types} on {next_date}.")
                if _set_display(led, types):
                    current_types = types
                    centre_toggle = True  # reset alternation on display change

        # Alternate centre LED every 3 seconds for dual-bin display
        if sorted(current_types) == [2, 3]:
            blue_info = get_bin_info(2)
            green_info = get_bin_info(3)
            led.set_centre(blue_info["colour_rgb"] if centre_toggle else green_info["colour_rgb"])
            centre_toggle = not centre_toggle

        time.sleep(3)


def main() -> None:
    config = load_config()

    led = LedController(
        gpio_pin=config["gpio_pin"],
        num_leds=config["num_leds"],
        brightness=config["brightness"],
    )

    if config.get("always_on", False):
        run_always_on(config, led)
    else:
        run_scheduled(config, led)


if __name__ == "__main__":
    main()
