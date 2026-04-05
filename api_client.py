"""
api_client.py — Liverpool City Council bin collection API client.

Handles fetching, parsing, and filtering of bin collection data.
"""
import json
from datetime import date, datetime, timedelta
from datetime import time as dtime
from pathlib import Path

import requests

CONFIG_PATH = Path(__file__).parent / "config.json"


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path) as f:
        return json.load(f)


def fetch_collections(uprn: str, num_dates: int, api_base_url: str, timeout: int = 10) -> list[dict]:
    """Make a raw API call and return the JSON response as a list of dicts."""
    url = f"{api_base_url}/api/Bins/{uprn}/{num_dates}"
    headers = {"Accept": "application/json"}
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.json()


def parse_collections(raw: list[dict]) -> list[dict]:
    """
    Parse the raw API response into a normalised list.

    Each item in the returned list has:
      - 'date': a datetime.date object
      - 'type': an int (1, 2, or 3)
    """
    results = []
    for entry in raw:
        collection_date = datetime.fromisoformat(entry["Date"]).date()
        results.append({
            "date": collection_date,
            "type": int(entry["Type"]),
        })
    return results


def _get_effective_min_date(cutoff_time: dtime | None = None) -> date:
    """
    Return the earliest date to treat as 'upcoming'.

    Normally this is today. If a cutoff_time is provided and the current time
    is at or past it, today's collection has already happened — so we return
    tomorrow, ensuring the display skips ahead to the next upcoming collection
    rather than one collected earlier today.
    """
    today = date.today()
    if cutoff_time is not None and datetime.now().time() >= cutoff_time:
        return today + timedelta(days=1)
    return today


def get_next_collections(
    uprn: str,
    num_dates: int,
    api_base_url: str,
    collection_cutoff_time: dtime | None = None,
) -> tuple[date | None, list[int]]:
    """
    Return the next upcoming collection date and all bin types due on that date.

    If collection_cutoff_time is provided and the current time is at or past
    it, today's collections are treated as already completed and skipped.

    Returns:
        (next_date, [type_int, ...])  — next_date is None and list is empty if nothing found.
    """
    raw = fetch_collections(uprn, num_dates, api_base_url)
    collections = parse_collections(raw)

    if not collections:
        return None, []

    min_date = _get_effective_min_date(collection_cutoff_time)
    upcoming = [c for c in collections if c["date"] >= min_date]

    if not upcoming:
        return None, []

    next_date = min(c["date"] for c in upcoming)
    types = [c["type"] for c in upcoming if c["date"] == next_date]
    return next_date, types
