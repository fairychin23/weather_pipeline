"""Step 2 of the weather pipeline: LOAD.

Reads every raw file, pulls out the fields we care about, and UPSERTs them
into Postgres: one row per (city, date).
  raw_archive/<range>/<city>.json   history from backfill.py (many days per file)
  raw/<date>/<city>.json            daily files from extract.py (one day per file)
The archive is loaded first and the daily files after, so if both ever cover
the same day, the daily file wins.

Run it as often as you like: an existing row is updated, never duplicated.
Because it reads ALL raw files, it is also how you "replay from raw".

Connection: set DATABASE_URL, or it defaults to the local "weather" database.
Never put your password in the code: it comes from PGPASSWORD or pgpass.conf.
"""
import json
import os
from pathlib import Path

import psycopg

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres@localhost:5432/weather"
)

UPSERT = """
INSERT INTO weather_daily (city, date, temp_max_c, temp_min_c, precip_mm)
VALUES (%(city)s, %(date)s, %(temp_max_c)s, %(temp_min_c)s, %(precip_mm)s)
ON CONFLICT (city, date) DO UPDATE SET
    temp_max_c = EXCLUDED.temp_max_c,
    temp_min_c = EXCLUDED.temp_min_c,
    precip_mm  = EXCLUDED.precip_mm,
    loaded_at  = now();
"""


def clean(path):
    """Turn one raw file into clean rows: one per day in the file."""
    raw = json.loads(path.read_text())
    daily = raw["daily"]
    return [
        {
            "city": path.stem,                  # manila.json -> "manila"
            "date": day,
            "temp_max_c": daily["temperature_2m_max"][i],
            "temp_min_c": daily["temperature_2m_min"][i],
            "precip_mm": daily["precipitation_sum"][i],
        }
        for i, day in enumerate(daily["time"])
    ]


def main():
    files = sorted(Path("raw_archive").glob("*/*.json")) + sorted(Path("raw").glob("*/*.json"))
    rows = [row for path in files for row in clean(path)]

    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(Path("create_table.sql").read_text())
        with conn.cursor() as cur:
            cur.executemany(UPSERT, rows)
        total = conn.execute("SELECT count(*) FROM weather_daily").fetchone()[0]
    # leaving the "with" block commits; if anything failed, nothing is saved

    print(f"upserted {len(rows)} rows, table now has {total} rows")


if __name__ == "__main__":
    main()
