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
from calima_api.ingestion.measurements import measurement_files, read_measurement_file
from calima_api.ingestion.stations import build_stations
from calima_api.models import CamsForecast, Measurement, Station

# Keeps each INSERT's bind-parameter count well under Postgres's limit (5 columns x
# 5000 rows = 25000 params per statement).
BATCH_SIZE = 5000

app = typer.Typer()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)


@app.callback()
def main() -> None:
    """Keeps Typer from collapsing to a single command while there is only one."""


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


@app.command("measurements")
def ingest_measurements() -> None:
    """Upsert hourly PM10 measurements from the EEA verified archive (one file per station)."""
    files = measurement_files()
    total_rows = 0

    with Session(engine) as session:
        for parquet_file in files:
            rows = read_measurement_file(parquet_file)
            for batch in itertools.batched(rows, BATCH_SIZE):
                stmt = insert(Measurement).values(list(batch))
                stmt = stmt.on_conflict_do_update(
                    index_elements=["station_code", "start_utc"],
                    set_={
                        "value": stmt.excluded.value,
                        "validity": stmt.excluded.validity,
                        "dataset": stmt.excluded.dataset,
                    },
                )
                session.execute(stmt)
            session.commit()
            total_rows += len(rows)
            logger.info("Upserted %s (%d rows)", Path(parquet_file).name, len(rows))

    logger.info("Upserted %d measurement rows total from %d files", total_rows, len(files))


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


if __name__ == "__main__":
    app()
