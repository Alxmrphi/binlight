"""
led_controller.py — NeoPixel Jewel LED control for BinLight.

Wraps the adafruit neopixel library. Handles LED state only — no timing or
scheduling logic lives here. All timing and looping belongs in main.py.

Jewel layout:
    Index 0  = centre LED
    Index 1–6 = outer ring (RING_A is one half, RING_B is the other)
"""
import time

import board
import neopixel

CENTRE = 0
RING_A = [1, 2, 3]  # blue side for dual-bin display
RING_B = [4, 5, 6]  # green side for dual-bin display

_WHITE = (255, 255, 255)
_OFF = (0, 0, 0)


class LedController:
    def __init__(self, gpio_pin: int, num_leds: int, brightness: float) -> None:
        pin = getattr(board, f"D{gpio_pin}")
        self._pixels = neopixel.NeoPixel(
            pin, num_leds, brightness=brightness, auto_write=False
        )

    def set_solid(self, rgb: tuple) -> None:
        """Set all LEDs to the same colour."""
        self._pixels.fill(rgb)
        self._pixels.show()

    def set_index(self, index: int, rgb: tuple) -> None:
        """Set a single LED by index."""
        self._pixels[index] = rgb
        self._pixels.show()

    def set_centre(self, rgb: tuple) -> None:
        """Set only the centre LED (index 0)."""
        self._pixels[CENTRE] = rgb
        self._pixels.show()

    def set_ring_split(self, colour_a: tuple, colour_b: tuple) -> None:
        """Set RING_A indices to colour_a and RING_B indices to colour_b."""
        for i in RING_A:
            self._pixels[i] = colour_a
        for i in RING_B:
            self._pixels[i] = colour_b
        self._pixels.show()

    def flash_error(self) -> None:
        """Flash all LEDs white 3 times, then turn off."""
        for _ in range(3):
            self._pixels.fill(_WHITE)
            self._pixels.show()
            time.sleep(0.5)
            self._pixels.fill(_OFF)
            self._pixels.show()
            time.sleep(0.5)

    def turn_off(self) -> None:
        """Turn all LEDs off."""
        self._pixels.fill(_OFF)
        self._pixels.show()
