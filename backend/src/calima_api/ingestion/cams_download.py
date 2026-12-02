"""Downloads today's CAMS global forecast run (00 UTC) - the daily update that feeds
calima-ingest cams-forecasts (see ingestion/cams.py). See spikes/download_cams.py for
the one-off historical backfill that uses the same request shape over whole half-years
instead of a single day.

Needs an Atmosphere Data Store key on whatever machine runs this (see
docs/data-sources.md): either a ~/.cdsapirc file, or the CDSAPI_URL/CDSAPI_KEY
environment variables, which cdsapi checks first - that's what production sets, since
mounting a dotfile into the container is one more moving part for no benefit.
"""

import logging
from datetime import UTC, date, datetime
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

logger = logging.getLogger(__name__)


def download_latest_run(run_date: date | None = None) -> Path:
    """Downloads the 00 UTC run for `run_date` (today, UTC, by default).

    Skips the request if that day's file already exists - a cron firing more than once
    for the same day (a retry, an overlapping run) never re-requests it, the same
    "already downloaded" guard the historical backfill uses.
    """
    run_date = run_date or datetime.now(UTC).date()
    target_file = OUTPUT_FOLDER / f"cams_{run_date:%Y-%m-%d}_{run_date:%Y-%m-%d}_00utc_3h.zip"

    if target_file.exists():
        logger.info("Skip %s (already downloaded)", target_file.name)
        return target_file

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
