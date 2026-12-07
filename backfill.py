"""Stretch goal: BACKFILL a whole year of history from Open-Meteo's archive API.

    py backfill.py                          the year before your first raw/ day
    py backfill.py 2025-12-04 2026-12-03    any range you like (from 1940 on)

One request per city for the whole range (not 365 requests!), saved UNTOUCHED:
    raw_archive/<start>_to_<end>/<city>.json

Then run load.py: it loads raw_archive/ first and raw/ after, with the same UPSERT.
Run this twice and you still have exactly 3 files: the folder name is the key.
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import requests

from extract import CITIES   # same three cities, defined in one place

URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch_history(lat, lon, start, end):
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "Asia/Manila",
        "start_date": start,
        "end_date": end,
    }
    response = requests.get(URL, params=params, timeout=60)
    response.raise_for_status()
    return response.json()


def pick_range():
    """The two dates from the command line, or the year before your daily data starts."""
    if len(sys.argv) == 3:
        try:
            start, end = date.fromisoformat(sys.argv[1]), date.fromisoformat(sys.argv[2])
        except ValueError:
            sys.exit("Use two dates as YYYY-MM-DD, e.g. py backfill.py 2025-12-04 2026-12-03")
    else:
        days = sorted(p.name for p in Path("raw").glob("????-??-??"))
        first = date.fromisoformat(days[0]) if days else date.today()
        end = first - timedelta(days=1)          # stop right before the daily files begin
        start = end - timedelta(days=364)        # 365 days in total
    if start > end:
        sys.exit(f"start {start} is after end {end}")
    return start.isoformat(), end.isoformat()


def main():
    start, end = pick_range()
    out_dir = Path("raw_archive") / f"{start}_to_{end}"
    out_dir.mkdir(parents=True, exist_ok=True)
    for city, (lat, lon) in CITIES.items():
        data = fetch_history(lat, lon, start, end)
        path = out_dir / f"{city}.json"
        path.write_text(json.dumps(data, indent=2))
        print(f"saved {path}  ({len(data['daily']['time'])} days)")


if __name__ == "__main__":
    main()