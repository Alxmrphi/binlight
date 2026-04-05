"""
bin_mapper.py — Maps API integer bin type codes to bin metadata.
"""
from datetime import date

BIN_INFO: dict[int, dict] = {
    1: {
        "name": "Purple bin",
        "description": "General waste",
        "colour_rgb": (128, 0, 128),
        "colour_name": "purple",
    },
    2: {
        "name": "Blue bin",
        "description": "Recycling",
        "colour_rgb": (0, 0, 255),
        "colour_name": "blue",
    },
    3: {
        "name": "Green bin",
        "description": "Garden waste",
        "colour_rgb": (0, 255, 0),
        "colour_name": "green",
    },
}


def get_bin_info(bin_type: int) -> dict | None:
    """Return metadata for a given integer bin type, or None if unknown."""
    return BIN_INFO.get(bin_type)


def describe_collection(next_date: date | None, types: list[int]) -> str:
    """Return a human-readable string describing the next bin collection."""
    if next_date is None or not types:
        return "No upcoming bin collection found."

    known_bins = [BIN_INFO[t] for t in sorted(types) if t in BIN_INFO]
    unknown_types = [t for t in types if t not in BIN_INFO]

    if unknown_types:
        return f"Unknown bin type(s) returned by API: {unknown_types}."

    date_str = next_date.strftime("%A %d %B %Y")

    if len(known_bins) == 1:
        b = known_bins[0]
        return f"Next collection: {b['name']} ({b['description']}) on {date_str}."

    parts = " and ".join(f"{b['name']} ({b['description']})" for b in known_bins)
    return f"Next collection: {parts} on {date_str}."
