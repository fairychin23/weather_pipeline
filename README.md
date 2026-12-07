# Daily weather pipeline

A small, real data pipeline: every morning it fetches the weather for **Manila, Cebu and Davao**
from the free [Open-Meteo](https://open-meteo.com/) API, keeps the raw JSON untouched, and loads a
clean table in **PostgreSQL**. It is idempotent (safe to run twice) and runs by itself with
**Windows Task Scheduler**, plus a one-off backfill of a full year of history.

```
Open-Meteo API ──> extract.py ──> raw/<date>/<city>.json ──> load.py ──> Postgres: weather_daily
Archive API ────> backfill.py ──> raw_archive/<range>/<city>.json ──┘
```

## Files

| File | What it does |
|---|---|
| `extract.py` | Fetches one day (today, or a date you pass) and saves the raw JSON untouched |
| `backfill.py` | Fetches a whole year from the archive API: one request per city |
| `create_table.sql` | The clean table, with `PRIMARY KEY (city, date)` |
| `load.py` | Cleans every raw file into rows and UPSERTs them (`INSERT ... ON CONFLICT DO UPDATE`) |
| `pipeline.py` | Runs it all (extract yesterday, extract today, load) and logs to `logs/pipeline.log` |

## Why it's idempotent

- **Raw files:** the file name is the key (`raw/2026-12-07/manila.json`), so a rerun overwrites instead of duplicating.
- **Table:** `PRIMARY KEY (city, date)` plus an UPSERT, so a rerun updates rows instead of adding new ones.
- **Replay from raw:** the table can always be rebuilt from the raw files, with zero API calls.

## Run it

```powershell
py -m pip install requests "psycopg[binary]"
& "C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres weather
py backfill.py      # optional: a year of history
py pipeline.py      # extract yesterday + today, then load
```

The database password is never in the code. Put it in `%APPDATA%\postgresql\pgpass.conf`:

```
localhost:5432:weather:postgres:your-password
```

## Schedule it (Windows)

```powershell
$action   = New-ScheduledTaskAction -Execute "C:\Windows\py.exe" -Argument "pipeline.py" -WorkingDirectory "<your project folder>"
$trigger  = New-ScheduledTaskTrigger -Daily -At 6am
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName "Weather pipeline" -Action $action -Trigger $trigger -Settings $settings
```

## What a year shows

From the backfilled year (Dec 2025 to Dec 2026): Manila had **8.2 mm** of rain in April and **632.9 mm**
in August (dry season vs wet season), and its hottest day was **36.6 °C on 2026-05-23**.
