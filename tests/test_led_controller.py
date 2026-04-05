"""Unit tests for led_controller.py."""
from unittest.mock import MagicMock, call, patch

import pytest

from led_controller import LedController

PURPLE = (128, 0, 128)
BLUE   = (0, 0, 255)
GREEN  = (0, 255, 0)
WHITE  = (255, 255, 255)
OFF    = (0, 0, 0)


@pytest.fixture
def mock_pixels():
    return MagicMock()


@pytest.fixture
def led(mock_pixels):
    with patch("led_controller.board"), \
         patch("led_controller.neopixel.NeoPixel", return_value=mock_pixels):
        yield LedController(gpio_pin=18, num_leds=7, brightness=0.5)


# ---------------------------------------------------------------------------
# set_solid
# ---------------------------------------------------------------------------

class TestSetSolid:
    def test_fills_all_leds_with_colour(self, led, mock_pixels):
        led.set_solid(PURPLE)
        mock_pixels.fill.assert_called_once_with(PURPLE)

    def test_calls_show(self, led, mock_pixels):
        led.set_solid(PURPLE)
        mock_pixels.show.assert_called_once()


# ---------------------------------------------------------------------------
# turn_off
# ---------------------------------------------------------------------------

class TestTurnOff:
    def test_fills_all_leds_with_off(self, led, mock_pixels):
        led.turn_off()
        mock_pixels.fill.assert_called_once_with(OFF)

    def test_calls_show(self, led, mock_pixels):
        led.turn_off()
        mock_pixels.show.assert_called_once()


# ---------------------------------------------------------------------------
# set_index
# ---------------------------------------------------------------------------

class TestSetIndex:
    def test_sets_correct_index_to_colour(self, led, mock_pixels):
        led.set_index(3, BLUE)
        mock_pixels.__setitem__.assert_called_with(3, BLUE)

    def test_calls_show(self, led, mock_pixels):
        led.set_index(0, GREEN)
        mock_pixels.show.assert_called_once()


# ---------------------------------------------------------------------------
# set_centre
# ---------------------------------------------------------------------------

class TestSetCentre:
    def test_sets_index_0_to_colour(self, led, mock_pixels):
        led.set_centre(BLUE)
        mock_pixels.__setitem__.assert_called_with(0, BLUE)

    def test_calls_show(self, led, mock_pixels):
        led.set_centre(BLUE)
        mock_pixels.show.assert_called_once()


# ---------------------------------------------------------------------------
# set_ring_split
# ---------------------------------------------------------------------------

class TestSetRingSplit:
    def test_sets_ring_a_indices_to_first_colour(self, led, mock_pixels):
        led.set_ring_split(BLUE, GREEN)
        for i in [1, 2, 3]:
            mock_pixels.__setitem__.assert_any_call(i, BLUE)

    def test_sets_ring_b_indices_to_second_colour(self, led, mock_pixels):
        led.set_ring_split(BLUE, GREEN)
        for i in [4, 5, 6]:
            mock_pixels.__setitem__.assert_any_call(i, GREEN)

    def test_calls_show_once(self, led, mock_pixels):
        led.set_ring_split(BLUE, GREEN)
        mock_pixels.show.assert_called_once()

    def test_colours_are_independent(self, led, mock_pixels):
        """RING_A and RING_B should receive different colours."""
        led.set_ring_split(BLUE, GREEN)
        ring_a_calls = [
            mock_pixels.__setitem__.call_args_list[i]
            for i in range(3)
        ]
        ring_b_calls = [
            mock_pixels.__setitem__.call_args_list[i]
            for i in range(3, 6)
        ]
        assert all(c == call(idx, BLUE)  for c, idx in zip(ring_a_calls, [1, 2, 3]))
        assert all(c == call(idx, GREEN) for c, idx in zip(ring_b_calls, [4, 5, 6]))


# ---------------------------------------------------------------------------
# flash_error
# ---------------------------------------------------------------------------

class TestFlashError:
    def test_flashes_white_exactly_three_times(self, led, mock_pixels):
        with patch("led_controller.time.sleep"):
            led.flash_error()
        white_calls = [c for c in mock_pixels.fill.call_args_list if c == call(WHITE)]
        assert len(white_calls) == 3

    def test_turns_off_between_flashes(self, led, mock_pixels):
        with patch("led_controller.time.sleep"):
            led.flash_error()
        off_calls = [c for c in mock_pixels.fill.call_args_list if c == call(OFF)]
        assert len(off_calls) == 3

    def test_ends_with_leds_off(self, led, mock_pixels):
        with patch("led_controller.time.sleep"):
            led.flash_error()
        assert mock_pixels.fill.call_args_list[-1] == call(OFF)

    def test_show_called_six_times(self, led, mock_pixels):
        with patch("led_controller.time.sleep"):
            led.flash_error()
        assert mock_pixels.show.call_count == 6
