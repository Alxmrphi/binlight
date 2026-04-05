#!/usr/bin/env python3
"""
set_colour.py — Manually set all LEDs to a solid colour.

Useful for demos or testing. Stop the binlight service first to prevent
it from overwriting the colour within 10 seconds:

    sudo systemctl stop binlight.service
    sudo python set_colour.py purple
    sudo systemctl start binlight.service   # when done

Usage:
    sudo python set_colour.py <colour>
    sudo python set_colour.py off

Available colours:
    purple, blue, green, red, yellow, white, off
"""
import sys

from api_client import load_config
from led_controller import LedController

COLOURS = {
    "purple": (128, 0, 128),
    "blue":   (0, 0, 255),
    "green":  (0, 255, 0),
    "red":    (255, 0, 0),
    "yellow": (255, 150, 0),
    "white":  (255, 255, 255),
    "off":    (0, 0, 0),
}


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1].lower() not in COLOURS:
        print("Usage: sudo python set_colour.py <colour>")
        print(f"Available colours: {', '.join(COLOURS)}")
        return

    colour_name = sys.argv[1].lower()
    config = load_config()
    led = LedController(
        gpio_pin=config["gpio_pin"],
        num_leds=config["num_leds"],
        brightness=config["brightness"],
    )
    led.set_solid(COLOURS[colour_name])
    print(f"LEDs set to {colour_name}.")


if __name__ == "__main__":
    main()
