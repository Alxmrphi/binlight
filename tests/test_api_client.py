"""Unit tests for api_client.py (all API calls mocked)."""
from contextlib import contextmanager
from datetime import date, datetime, time as dtime
from unittest.mock import MagicMock, patch

import pytest

from api_client import _get_effective_min_date, get_next_collections, parse_collections

# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

SAMPLE_RAW = [
    {"Date": "2026-03-30T00:00:00", "Type": 1, "CalendarNumber": 6},
    {"Date": "2026-04-06T00:00:00", "Type": 2, "CalendarNumber": 6},
    {"Date": "2026-04-06T00:00:00", "Type": 3, "CalendarNumber": 6},
]


# ---------------------------------------------------------------------------
# parse_collections
# ---------------------------------------------------------------------------

def test_parse_collections_returns_correct_dates():
    parsed = parse_collections(SAMPLE_RAW)
    assert parsed[0]["date"] == date(2026, 3, 30)
    assert parsed[1]["date"] == date(2026, 4, 6)
    assert parsed[2]["date"] == date(2026, 4, 6)


def test_parse_collections_returns_integer_types():
    parsed = parse_collections(SAMPLE_RAW)
    assert parsed[0]["type"] == 1
    assert parsed[1]["type"] == 2
    assert parsed[2]["type"] == 3


def test_parse_collections_coerces_string_type():
    """Type field should be coerced to int even if the API ever returns strings."""
    raw = [{"Date": "2026-04-06T00:00:00", "Type": "2", "CalendarNumber": 6}]
    parsed = parse_collections(raw)
    assert parsed[0]["type"] == 2
    assert isinstance(parsed[0]["type"], int)


def test_parse_collections_empty_input():
    assert parse_collections([]) == []


# ---------------------------------------------------------------------------
# get_next_collections
# ---------------------------------------------------------------------------

def _mock_fetch(raw):
    """Return a patcher that replaces fetch_collections with a fixed response."""
    return patch("api_client.fetch_collections", return_value=raw)


def test_get_next_collections_single_bin(freeze_date_to):
    """Type 1 on its own date is returned correctly."""
    raw = [{"Date": "2026-03-30T00:00:00", "Type": 1, "CalendarNumber": 6}]
    with freeze_date_to(date(2026, 3, 30)), _mock_fetch(raw):
        next_date, types = get_next_collections("123", 3, "https://example.com")
    assert next_date == date(2026, 3, 30)
    assert types == [1]


def test_get_next_collections_dual_bin(freeze_date_to):
    """Types 2 and 3 sharing a date are both returned."""
    raw = [
        {"Date": "2026-04-06T00:00:00", "Type": 2, "CalendarNumber": 6},
        {"Date": "2026-04-06T00:00:00", "Type": 3, "CalendarNumber": 6},
    ]
    with freeze_date_to(date(2026, 4, 6)), _mock_fetch(raw):
        next_date, types = get_next_collections("123", 3, "https://example.com")
    assert next_date == date(2026, 4, 6)
    assert sorted(types) == [2, 3]


def test_get_next_collections_picks_soonest_date(freeze_date_to):
    """When multiple future dates exist, the nearest one is chosen."""
    with freeze_date_to(date(2026, 3, 29)), _mock_fetch(SAMPLE_RAW):
        next_date, types = get_next_collections("123", 3, "https://example.com")
    assert next_date == date(2026, 3, 30)
    assert types == [1]


def test_get_next_collections_excludes_past_dates(freeze_date_to):
    """Dates before today are ignored."""
    raw = [
        {"Date": "2026-03-29T00:00:00", "Type": 1, "CalendarNumber": 6},  # yesterday
        {"Date": "2026-04-06T00:00:00", "Type": 2, "CalendarNumber": 6},
        {"Date": "2026-04-06T00:00:00", "Type": 3, "CalendarNumber": 6},
    ]
    with freeze_date_to(date(2026, 3, 30)), _mock_fetch(raw):
        next_date, types = get_next_collections("123", 3, "https://example.com")
    assert next_date == date(2026, 4, 6)
    assert sorted(types) == [2, 3]


def test_get_next_collections_empty_response(freeze_date_to):
    with freeze_date_to(date(2026, 3, 30)), _mock_fetch([]):
        next_date, types = get_next_collections("123", 3, "https://example.com")
    assert next_date is None
    assert types == []


def test_get_next_collections_all_dates_in_past(freeze_date_to):
    raw = [{"Date": "2026-01-01T00:00:00", "Type": 1, "CalendarNumber": 6}]
    with freeze_date_to(date(2026, 3, 30)), _mock_fetch(raw):
        next_date, types = get_next_collections("123", 3, "https://example.com")
    assert next_date is None
    assert types == []


# ---------------------------------------------------------------------------
# _get_effective_min_date — collection cutoff logic
# ---------------------------------------------------------------------------

@contextmanager
def _freeze_api_datetime_to(frozen_dt: datetime):
    """Patch api_client.datetime so datetime.now() returns frozen_dt."""
    with patch("api_client.datetime") as mock_dt:
        mock_dt.now.return_value = frozen_dt
        mock_dt.fromisoformat.side_effect = datetime.fromisoformat
        yield mock_dt


MONDAY = date(2026, 4, 6)


def test_effective_min_date_no_cutoff():
    """Without a cutoff, always returns today regardless of time."""
    result = _get_effective_min_date(None)
    assert result == date.today()


def test_effective_min_date_before_cutoff(freeze_date_to):
    """Before cutoff time on collection day, returns today."""
    cutoff = dtime(7, 0)
    with freeze_date_to(MONDAY), _freeze_api_datetime_to(datetime(2026, 4, 6, 6, 0)):
        result = _get_effective_min_date(cutoff)
    assert result == MONDAY


def test_effective_min_date_at_cutoff(freeze_date_to):
    """Exactly at cutoff time, returns tomorrow (cutoff is inclusive)."""
    cutoff = dtime(7, 0)
    with freeze_date_to(MONDAY), _freeze_api_datetime_to(datetime(2026, 4, 6, 7, 0)):
        result = _get_effective_min_date(cutoff)
    assert result == date(2026, 4, 7)


def test_effective_min_date_after_cutoff(freeze_date_to):
    """After cutoff time, returns tomorrow."""
    cutoff = dtime(7, 0)
    with freeze_date_to(MONDAY), _freeze_api_datetime_to(datetime(2026, 4, 6, 8, 30)):
        result = _get_effective_min_date(cutoff)
    assert result == date(2026, 4, 7)


# ---------------------------------------------------------------------------
# get_next_collections — cutoff integration
# ---------------------------------------------------------------------------

def test_get_next_collections_before_cutoff_shows_today(freeze_date_to):
    """Before 7am on collection day, today's collection is still returned."""
    raw = [
        {"Date": "2026-04-06T00:00:00", "Type": 2, "CalendarNumber": 6},
        {"Date": "2026-04-06T00:00:00", "Type": 3, "CalendarNumber": 6},
        {"Date": "2026-04-13T00:00:00", "Type": 1, "CalendarNumber": 6},
    ]
    cutoff = dtime(7, 0)
    with freeze_date_to(MONDAY), \
         _freeze_api_datetime_to(datetime(2026, 4, 6, 6, 0)), \
         _mock_fetch(raw):
        next_date, types = get_next_collections("123", 3, "https://example.com", collection_cutoff_time=cutoff)
    assert next_date == MONDAY
    assert sorted(types) == [2, 3]


def test_get_next_collections_after_cutoff_skips_to_next(freeze_date_to):
    """After 7am on collection day, skips today and returns next week's collection."""
    raw = [
        {"Date": "2026-04-06T00:00:00", "Type": 2, "CalendarNumber": 6},
        {"Date": "2026-04-06T00:00:00", "Type": 3, "CalendarNumber": 6},
        {"Date": "2026-04-13T00:00:00", "Type": 1, "CalendarNumber": 6},
    ]
    cutoff = dtime(7, 0)
    with freeze_date_to(MONDAY), \
         _freeze_api_datetime_to(datetime(2026, 4, 6, 8, 0)), \
         _mock_fetch(raw):
        next_date, types = get_next_collections("123", 3, "https://example.com", collection_cutoff_time=cutoff)
    assert next_date == date(2026, 4, 13)
    assert types == [1]
