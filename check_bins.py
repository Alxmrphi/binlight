#!/usr/bin/env python3
"""
check_bins.py — Query the Liverpool City Council bin collection API
and print the next scheduled collection in plain text.

Usage:
    python check_bins.py

Requires your UPRN to be set in config.json.
"""
from api_client import get_next_collections, load_config
from bin_mapper import describe_collection


def main() -> None:
    config = load_config()
    uprn = config["uprn"]

    if uprn == "YOUR_UPRN_HERE":
        print("ERROR: Please set your UPRN in config.json before running this script.")
        print("Find your UPRN at: https://www.findmyaddress.co.uk/search")
        return

    num_dates = config.get("num_dates", 3)
    api_base_url = config["api_base_url"]

    print(f"Querying Liverpool City Council API for UPRN {uprn}...")

    try:
        next_date, types = get_next_collections(uprn, num_dates, api_base_url)
    except Exception as e:
        print(f"ERROR: Could not retrieve bin collection data.\n{e}")
        return

    print(describe_collection(next_date, types))


if __name__ == "__main__":
    main()
