"""Step 1 of the weather pipeline: EXTRACT.

Calls the free Open-Meteo API for each city and saves the response
UNTOUCHED as raw JSON: raw/<date>/<city>.json

    py extract.py               today's weather
    py extract.py 2026-12-06    a day you missed (a "backfill")

Run it twice for the same day and you still have exactly 3 files:
the file name is the key, so a rerun overwrites instead of duplicating.
"""
import json
import sys
from datetime import date
from pathlib import Path

import requests

CITIES = {
    "manila": (14.5995, 120.9842),
    "cebu": (10.3157, 123.8854),
    "davao": (7.1907, 125.4553),
}

URL = "https://api.open-meteo.com/v1/forecast"


def fetch_weather(lat, lon, day):
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "Asia/Manila",
        "start_date": day,  # asking for one exact day,
        "end_date": day,    # today or in the past
    }
    response = requests.get(URL, params=params, timeout=30)
    response.raise_for_status()  # stop loudly on a 4xx/5xx
    return response.json()


def pick_day():
    """Today, or the date given on the command line (YYYY-MM-DD)."""
    if len(sys.argv) < 2:
        return date.today().isoformat()
    try:
        day = date.fromisoformat(sys.argv[1])
    except ValueError:
        sys.exit(f"'{sys.argv[1]}' is not a date. Use YYYY-MM-DD, e.g. 2026-12-06")
    if day > date.today():
        sys.exit(f"{day} is in the future: there is no weather to save yet")
    return day.isoformat()


def main():
    day = pick_day()
    out_dir = Path("raw") / day
    out_dir.mkdir(parents=True, exist_ok=True)

    for city, (lat, lon) in CITIES.items():
        data = fetch_weather(lat, lon, day)
        path = out_dir / f"{city}.json"
        path.write_text(json.dumps(data, indent=2))
        print(f"saved {path}")


if __name__ == "__main__":
    main()
