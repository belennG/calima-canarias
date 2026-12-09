"""Downloads the recent CAMS global forecast runs (00 UTC) - the daily update that feeds
calima-ingest cams-forecasts (see ingestion/cams.py). See
spikes/src/spikes/download_cams.py for the one-off historical backfill that uses the same
request shape over whole half-years instead of a single day.

Each run gets its own file, and any run from the last CATCH_UP_DAYS days that has no
file yet is requested again, so a day the download missed (the ADS was late, the
droplet was down) is picked up by the next day's run instead of being lost.

Needs an Atmosphere Data Store key on whatever machine runs this (see
docs/data-sources.md): either a ~/.cdsapirc file, or the CDSAPI_URL/CDSAPI_KEY
environment variables, which cdsapi checks first - that's what production sets, since
mounting a dotfile into the container is one more moving part for no benefit.
"""

import logging
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import cdsapi

from calima_api.ingestion.paths import DATA_DIR

DATASET = "cams-global-atmospheric-composition-forecasts"
VARIABLES = ["particulate_matter_10um", "dust_aerosol_optical_depth_550nm"]
LEADTIME_HOURS = [str(hour) for hour in range(0, 73, 3)]  # 0, 3, 6, ..., 72
AREA = [30, -19, 27, -13]  # North, West, South, East
# Same folder and file-naming scheme as the historical backfill, so forecast_files()
# (ingestion/cams.py) picks up daily downloads exactly like it does backfilled ones.
OUTPUT_FOLDER = DATA_DIR / "raw" / "cams" / "forecasts_3h"

# ECMWF guarantees the 00 UTC run on the ADS by 10:00 UTC. Before that, a request for
# the day's run is rejected as "not a valid combination of values". Source: "Data
# availability" in https://confluence.ecmwf.int/display/CKB/CAMS:+Global+atmospheric+composition+forecast+data+documentation
RUN_PUBLISHED_BY_UTC = time(10, 0)
# How far back a run re-requests the days it does not have yet: enough to cover a
# week-long outage, small enough that a wrong date can never queue hundreds of requests.
CATCH_UP_DAYS = 7

logger = logging.getLogger(__name__)


class MissingRunsError(RuntimeError):
    """Some runs could not be downloaded. The ones that could are kept."""


def latest_published_run_date(now: datetime) -> date:
    """The newest 00 UTC run the ADS is guaranteed to have at `now` (a UTC datetime)."""
    today = now.astimezone(UTC).date()
    if now.astimezone(UTC).time() >= RUN_PUBLISHED_BY_UTC:
        return today
    return today - timedelta(days=1)


def run_file(run_date: date, folder: Path = OUTPUT_FOLDER) -> Path:
    return folder / f"cams_{run_date:%Y-%m-%d}_{run_date:%Y-%m-%d}_00utc_3h.zip"


def runs_to_download(now: datetime, folder: Path = OUTPUT_FOLDER) -> list[date]:
    """Published runs from the last CATCH_UP_DAYS days that have no file yet, oldest first."""
    latest = latest_published_run_date(now)
    recent_runs = [latest - timedelta(days=days_back) for days_back in reversed(range(CATCH_UP_DAYS))]
    return [run_date for run_date in recent_runs if not run_file(run_date, folder).exists()]


def download_run(run_date: date) -> Path:
    """Downloads the 00 UTC run for `run_date` (blocks while the request waits in the ADS queue)."""
    target_file = run_file(run_date)
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    request = {
        "variable": VARIABLES,
        "date": [f"{run_date:%Y-%m-%d}/{run_date:%Y-%m-%d}"],
        "time": ["00:00"],
        "leadtime_hour": LEADTIME_HOURS,
        "type": ["forecast"],
        "data_format": "netcdf_zip",
        "area": AREA,
    }

    logger.info("Requesting %s", target_file.name)

    # Download to a temporary name first, so a download cut halfway never leaves a
    # broken file at the real name for the ingestion step to pick up.
    partial_file = target_file.with_suffix(".part")
    cdsapi.Client().retrieve(DATASET, request).download(str(partial_file))
    partial_file.rename(target_file)

    logger.info("Saved %s", target_file.name)
    return target_file


def download_missing_runs(now: datetime | None = None) -> list[Path]:
    """Downloads every run runs_to_download() lists, and returns the files it saved.

    One failed day does not stop the others. If any failed, raises MissingRunsError at
    the end (so the command exits with an error and Sentry hears about it); the next
    run retries those days, as long as they are still within CATCH_UP_DAYS.
    """
    run_dates = runs_to_download(now or datetime.now(UTC))
    if not run_dates:
        logger.info("No CAMS run to download: the last %d days are all on disk", CATCH_UP_DAYS)
        return []

    saved_files = []
    failed_dates = []
    for run_date in run_dates:
        try:
            saved_files.append(download_run(run_date))
        except Exception:
            logger.exception("Could not download the CAMS run of %s", run_date)
            failed_dates.append(run_date)

    if failed_dates:
        raise MissingRunsError(
            f"Could not download the CAMS runs of {', '.join(f'{day:%Y-%m-%d}' for day in failed_dates)}"
        )
    return saved_files
