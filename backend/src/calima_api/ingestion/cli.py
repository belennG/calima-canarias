"""Ingestion CLI. Every command is idempotent: running it twice upserts the same
rows instead of duplicating them.
"""

import itertools
import logging
from pathlib import Path

import typer
from geoalchemy2 import WKTElement
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from calima_api.database import engine
from calima_api.episodes.detection import detect_episodes, save_episodes
from calima_api.ingestion.altitude import fetch_elevations
from calima_api.ingestion.cams import extract_station_forecasts, forecast_files, open_forecast_dataset
from calima_api.ingestion.cams_download import download_missing_runs as download_missing_cams_runs
from calima_api.ingestion.eea_download import download_all as download_eea_up_to_date_files
from calima_api.ingestion.measurements import (
    UP_TO_DATE_GLOB,
    VERIFIED_GLOB,
    latest_stored_hour_per_station,
    measurement_files,
    read_measurement_file,
    rows_for_known_stations,
    rows_since_latest_stored,
)
from calima_api.ingestion.stations import build_stations
from calima_api.models import CamsForecast, Dataset, Measurement, Station
from calima_api.monitoring import init_sentry
from calima_api.verification.store import compute_and_store_all

# Keeps each INSERT's bind-parameter count well under Postgres's limit of 65,535 (at
# most 6 columns x 5000 rows = 30,000 params per statement).
BATCH_SIZE = 5000

app = typer.Typer()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)


@app.callback()
def main() -> None:
    """Runs before every command. Also keeps Typer from collapsing to a single command."""
    # A failing cron job (EEA, CAMS) is reported like an API error, not only written to
    # its log file on the droplet.
    init_sentry()


@app.command("stations")
def ingest_stations() -> None:
    """Upsert every station that has measurement data (see ingestion/stations.py)."""
    stations = build_stations()

    with Session(engine) as session:
        for station in stations:
            location = WKTElement(f"POINT({station['longitude']} {station['latitude']})", srid=4326)
            values = {
                "station_code": station["station_code"],
                "eea_code": station["eea_code"],
                "name": station["name"],
                "island": station["island"],
                "altitude_m": station["altitude_m"],
                "station_type": station["station_type"],
                "station_area": station["station_area"],
                "location": location,
            }
            stmt = insert(Station).values(**values)
            stmt = stmt.on_conflict_do_update(index_elements=["station_code"], set_=values)
            session.execute(stmt)
        session.commit()

    logger.info("Upserted %d stations", len(stations))


@app.command("backfill-altitude")
def backfill_altitude() -> None:
    """Fill altitude_m from Open-Elevation for stations that have none."""
    with Session(engine) as session:
        rows = session.execute(
            select(Station.station_code, func.ST_Y(Station.location), func.ST_X(Station.location)).where(
                Station.altitude_m.is_(None)
            )
        ).all()

        if not rows:
            logger.info("No stations missing altitude_m")
            return

        elevations = fetch_elevations([tuple(row) for row in rows])
        for station_code, elevation in elevations.items():
            session.execute(update(Station).where(Station.station_code == station_code).values(altitude_m=elevation))
        session.commit()

    logger.info("Backfilled altitude_m for %d stations", len(elevations))


def _upsert_measurements(session: Session, rows: list[dict]) -> None:
    for batch in itertools.batched(rows, BATCH_SIZE):
        stmt = insert(Measurement).values(list(batch))
        stmt = stmt.on_conflict_do_update(
            index_elements=["station_code", "start_utc"],
            set_={
                "value": stmt.excluded.value,
                "validity": stmt.excluded.validity,
                "dataset": stmt.excluded.dataset,
            },
            # Verified always wins over up-to-date for the same hour, never the other
            # way round (see docs/decisions.md): an up-to-date row may overwrite an
            # empty slot or another up-to-date row, but not a verified one.
            where=(Measurement.dataset != Dataset.VERIFIED) | (stmt.excluded.dataset == Dataset.VERIFIED),
        )
        session.execute(stmt)


def _upsert_cams_forecasts(session: Session, rows: list[dict]) -> None:
    for batch in itertools.batched(rows, BATCH_SIZE):
        stmt = insert(CamsForecast).values(list(batch))
        stmt = stmt.on_conflict_do_update(
            index_elements=["station_code", "run_time", "lead_time_hours"],
            set_={
                "valid_time": stmt.excluded.valid_time,
                "pm10_forecast_ugm3": stmt.excluded.pm10_forecast_ugm3,
                "dust_aod_550": stmt.excluded.dust_aod_550,
            },
        )
        session.execute(stmt)


@app.command("measurements")
def ingest_measurements() -> None:
    """Upsert hourly PM10 measurements from the EEA verified archive (one file per station)."""
    files = measurement_files(VERIFIED_GLOB)
    total_rows = 0

    with Session(engine) as session:
        for parquet_file in files:
            rows = read_measurement_file(parquet_file, Dataset.VERIFIED)
            _upsert_measurements(session, rows)
            session.commit()
            total_rows += len(rows)
            logger.info("Upserted %s (%d rows)", Path(parquet_file).name, len(rows))

    logger.info("Upserted %d measurement rows total from %d files", total_rows, len(files))


@app.command("download-measurements-up-to-date")
def download_measurements_up_to_date() -> None:
    """Refresh the EEA up-to-date PM10 files from the EEA API (see ingestion/eea_download.py).

    Run before measurements-up-to-date, which reads from the files this saves.
    """
    count = download_eea_up_to_date_files()
    logger.info("Downloaded %d up-to-date station files", count)


@app.command("measurements-up-to-date")
def ingest_measurements_up_to_date() -> None:
    """Upsert near-real-time PM10 from the EEA up-to-date archive (one file per station).

    Never overwrites a verified reading for the same hour. Skips any station code not
    already in `stations` - the up-to-date feed can include a station the verified
    archive has never seen, and we have no metadata (coordinates, island) to place a
    brand-new station on the map responsibly - see docs/decisions.md.

    Each file holds the whole year so far, so only rows from each station's latest
    stored hour minus a safety margin are upserted (see ingestion/measurements.py).
    """
    files = measurement_files(UP_TO_DATE_GLOB)
    total_rows = 0

    with Session(engine) as session:
        known_station_codes = set(session.execute(select(Station.station_code)).scalars().all())
        latest_by_station = latest_stored_hour_per_station(session)

        for parquet_file in files:
            rows = read_measurement_file(parquet_file, Dataset.UP_TO_DATE)
            unknown_codes = {row["station_code"] for row in rows} - known_station_codes
            if unknown_codes:
                logger.warning("Skipping unknown station code(s) %s (not in stations table)", unknown_codes)
                rows = rows_for_known_stations(rows, known_station_codes)
            rows = rows_since_latest_stored(rows, latest_by_station)
            if not rows:
                continue

            _upsert_measurements(session, rows)
            session.commit()
            total_rows += len(rows)
            logger.info("Upserted %s (%d rows)", Path(parquet_file).name, len(rows))

    logger.info("Upserted %d up-to-date measurement rows total from %d files", total_rows, len(files))


@app.command("download-cams-latest")
def download_cams_latest() -> None:
    """Download the CAMS 00 UTC runs of the last few days not on disk yet (see ingestion/cams_download.py).

    Usually that is just today's run; after a missed day it also fetches the days it
    missed. Run before cams-forecasts, which reads from the files this saves. Can take a
    long time - ADS requests queue, sometimes for hours (see docs/decisions.md) - so this
    blocks until the downloads finish rather than returning early.
    """
    saved_files = download_missing_cams_runs()
    logger.info("Downloaded %d CAMS run(s)", len(saved_files))


@app.command("cams-forecasts")
def ingest_cams_forecasts() -> None:
    """Upsert CAMS forecasts (PM10, dust AOD) at each station's nearest grid cell."""
    files = forecast_files()

    with Session(engine) as session:
        stations = session.execute(
            select(Station.station_code, func.ST_Y(Station.location), func.ST_X(Station.location))
        ).all()

        total_rows = 0
        for zip_path in files:
            dataset = open_forecast_dataset(zip_path)
            file_rows = 0
            for station_code, latitude, longitude in stations:
                rows = extract_station_forecasts(dataset, station_code, latitude, longitude)
                _upsert_cams_forecasts(session, rows)
                file_rows += len(rows)
            session.commit()
            total_rows += file_rows
            logger.info("Upserted %s (%d stations, %d rows)", Path(zip_path).name, len(stations), file_rows)

    logger.info("Upserted %d CAMS forecast rows total from %d files", total_rows, len(files))


@app.command("detect-episodes")
def run_detect_episodes() -> None:
    """Detect episodes from the measurements already loaded, and save them (see episodes/detection.py)."""
    with Session(engine) as session:
        episodes = detect_episodes(session)
        saved = save_episodes(session, episodes)

    logger.info("Saved %d episodes", saved)


@app.command("compute-verification")
def run_compute_verification() -> None:
    """Compute every set of forecast verification metrics and store it for the API."""
    with Session(engine) as session:
        compute_and_store_all(session)

    logger.info("Stored the forecast verification metrics")


if __name__ == "__main__":
    app()
