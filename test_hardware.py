#!/usr/bin/env python3
"""
test_hardware.py — Manual LED hardware verification script.

Run this after wiring up the NeoPixel Jewel to confirm all LEDs work and
to identify the physical position of each LED index on the Jewel PCB.

Usage:
    sudo python test_hardware.py

Sequence:
    1. Each LED lit individually in white (1 second each, index 0 to 6)
    2. All 7 LEDs solid purple (3 seconds)
    3. Blue/green split with alternating centre LED (6 seconds)
    4. All LEDs off
"""
import time

from api_client import load_config
from led_controller import LedController, RING_A, RING_B

PURPLE = (128, 0, 128)
BLUE   = (0, 0, 255)
GREEN  = (0, 255, 0)
WHITE  = (255, 255, 255)


def main() -> None:
    config = load_config()
    led = LedController(
        gpio_pin=config["gpio_pin"],
        num_leds=config["num_leds"],
        brightness=config["brightness"],
    )

    print("Step 1: Lighting each LED individually in white (1 second each)...")
    led.turn_off()
    for i in range(config["num_leds"]):
        print(f"  LED index {i}")
        led.set_index(i, WHITE)
        time.sleep(1)
        led.turn_off()

    print("Step 2: All 7 LEDs solid purple (3 seconds)...")
    led.set_solid(PURPLE)
    time.sleep(3)

    print("Step 3: Blue/green split with alternating centre LED (6 seconds)...")
    led.set_ring_split(BLUE, GREEN)
    centre_toggle = True
    for _ in range(4):  # 4 × 1.5 s = 6 seconds
        led.set_centre(BLUE if centre_toggle else GREEN)
        centre_toggle = not centre_toggle
        time.sleep(1.5)

    print("Step 4: All LEDs off.")
    led.turn_off()
    print("Hardware test complete.")


if __name__ == "__main__":
    main()
