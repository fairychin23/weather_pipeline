"""The whole pipeline in one go: this is what Task Scheduler runs at 6 AM.

    py pipeline.py

1. extract yesterday again  (at 6 AM yesterday is finished, so its numbers are final)
2. extract today            (so far, a forecast; tomorrow's run will finalize it)
3. load everything          (UPSERT: re-fetched days are updated, never duplicated)

Every run is written to logs/pipeline.log, because when Task Scheduler runs it
at 6 AM there is no terminal window for you to read.

The password comes from your pgpass.conf file, never from this code.
"""
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent   # the project folder, wherever we're started from
LOG = HERE / "logs" / "pipeline.log"


def log(message):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {message}"
    print(line)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(*args):
    """Run one step, e.g. run("extract.py", "2026-12-06"). Stop if it fails."""
    log("running " + " ".join(args))
    result = subprocess.run([sys.executable, *args], cwd=HERE,
                            capture_output=True, text=True)
    for line in (result.stdout + result.stderr).splitlines():
        log("    " + line)
    if result.returncode != 0:
        log(f"FAILED: {args[0]} exited with code {result.returncode}")
        sys.exit(1)   # Task Scheduler then shows this run as failed


def main():
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    log("=== pipeline start ===")
    run("extract.py", yesterday)
    run("extract.py")
    run("load.py")
    log("=== pipeline done ===")


if __name__ == "__main__":
    main()