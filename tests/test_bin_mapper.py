"""Unit tests for bin_mapper.py."""
from datetime import date

import pytest

from bin_mapper import BIN_INFO, describe_collection, get_bin_info


# ---------------------------------------------------------------------------
# get_bin_info
# ---------------------------------------------------------------------------

def test_get_bin_info_type_1():
    info = get_bin_info(1)
    assert info["colour_name"] == "purple"
    assert info["colour_rgb"] == (128, 0, 128)
    assert "General waste" in info["description"]


def test_get_bin_info_type_2():
    info = get_bin_info(2)
    assert info["colour_name"] == "blue"
    assert info["colour_rgb"] == (0, 0, 255)
    assert "Recycling" in info["description"]


def test_get_bin_info_type_3():
    info = get_bin_info(3)
    assert info["colour_name"] == "green"
    assert info["colour_rgb"] == (0, 255, 0)
    assert "Garden waste" in info["description"]


def test_get_bin_info_unknown_type_returns_none():
    assert get_bin_info(0) is None
    assert get_bin_info(99) is None


# ---------------------------------------------------------------------------
# describe_collection
# ---------------------------------------------------------------------------

MONDAY = date(2026, 3, 30)  # a known Monday


def test_describe_collection_no_date():
    result = describe_collection(None, [])
    assert "No upcoming" in result


def test_describe_collection_empty_types():
    result = describe_collection(MONDAY, [])
    assert "No upcoming" in result


def test_describe_collection_single_purple_bin():
    result = describe_collection(MONDAY, [1])
    assert "Purple bin" in result
    assert "General waste" in result
    assert "Monday" in result


def test_describe_collection_dual_blue_green_bins():
    result = describe_collection(MONDAY, [2, 3])
    assert "Blue bin" in result
    assert "Green bin" in result
    assert "Monday" in result


def test_describe_collection_dual_bin_order_independent():
    """Types [3, 2] should produce the same output as [2, 3]."""
    result_a = describe_collection(MONDAY, [2, 3])
    result_b = describe_collection(MONDAY, [3, 2])
    assert result_a == result_b


def test_describe_collection_unknown_type():
    result = describe_collection(MONDAY, [99])
    assert "Unknown" in result


def test_describe_collection_date_format():
    result = describe_collection(MONDAY, [1])
    assert "30 March 2026" in result
