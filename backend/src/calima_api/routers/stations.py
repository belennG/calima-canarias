"""GET /stations: every station as a GeoJSON FeatureCollection, for the map.
GET /stations/current: each station's latest PM10 reading, for the Now page.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from calima_api.database import get_db
from calima_api.models import Dataset, Measurement, Station

router = APIRouter()

# How old a station's latest reading has to be before the Now page flags it as stale.
# 7 days, not "since the last ingest run": up-to-date ingestion is manual/unscheduled so
# far (see docs/decisions.md), and a few quiet days between runs should not falsely flag
# every station - only ones that have genuinely stopped reporting.
STALE_AFTER = timedelta(days=7)


def pm10_level(value: float) -> str:
    """Plain-language reading of a PM10 value, for the popup - same boundaries as the Now
    page's color scale (docs/decisions.md): the historical median, the WHO daily
    guideline, and the EU daily limit, not arbitrary cutoffs."""
    if value < 20:
        return "bajo"
    if value < 45:
        return "moderado"
    if value < 50:
        return "elevado (cerca del límite diario de la UE)"
    return "alto (supera el límite diario de la UE)"


def station_to_feature(station: Station, longitude: float, latitude: float) -> dict:
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
        "properties": {
            "station_code": station.station_code,
            "eea_code": station.eea_code,
            "name": station.name,
            "island": station.island.value,
            "altitude_m": station.altitude_m,
            "station_type": station.station_type.value if station.station_type else None,
            "station_area": station.station_area.value if station.station_area else None,
        },
    }


def current_station_to_feature(
    station: Station,
    longitude: float,
    latitude: float,
    start_utc: datetime,
    value: float,
    dataset: Dataset,
    now: datetime,
) -> dict:
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
        "properties": {
            "station_code": station.station_code,
            "name": station.name,
            "island": station.island.value,
            "start_utc": start_utc.isoformat(),
            # ArcGIS's popup auto-formats a Date-typed field using the browser's own
            # locale (month-first for an en-US browser) - this fixed, day-first string
            # is what the popup actually displays, independent of that.
            "start_utc_label": start_utc.strftime("%d/%m/%Y, %H:%M"),
            "value": value,
            "level": pm10_level(value),
            "dataset": dataset.value,
            # 1 once this station has gone quiet for a while (see STALE_AFTER), else 0 -
            # an int, not a bool, so ArcGIS's definitionExpression can match it
            # unambiguously. The Now page uses this to flag a station instead of
            # coloring an old reading as if it were current (docs/decisions.md).
            "stale": int(now - start_utc > STALE_AFTER),
        },
    }


@router.get("/stations")
def list_stations(db: Session = Depends(get_db)) -> dict:
    rows = db.execute(
        select(Station, func.ST_X(Station.location), func.ST_Y(Station.location))
    ).all()
    return {
        "type": "FeatureCollection",
        "features": [station_to_feature(station, lon, lat) for station, lon, lat in rows],
    }


@router.get("/stations/current")
def list_stations_current(db: Session = Depends(get_db)) -> dict:
    """Each station's most recent valid reading - verified or up-to-date, whichever is
    newer (see docs/decisions.md: up-to-date only ever fills in hours verified hasn't
    reached yet, so "most recent" and "most trustworthy" point at the same row)."""
    latest_per_station = (
        select(Measurement.station_code, func.max(Measurement.start_utc).label("start_utc"))
        .where(Measurement.value.is_not(None))
        .group_by(Measurement.station_code)
        .subquery()
    )

    rows = db.execute(
        select(
            Station,
            func.ST_X(Station.location),
            func.ST_Y(Station.location),
            Measurement.start_utc,
            Measurement.value,
            Measurement.dataset,
        )
        .join(latest_per_station, latest_per_station.c.station_code == Station.station_code)
        .join(
            Measurement,
            (Measurement.station_code == latest_per_station.c.station_code)
            & (Measurement.start_utc == latest_per_station.c.start_utc),
        )
    ).all()

    now = datetime.utcnow()  # naive, like start_utc: this column has no timezone, see models.py
    return {
        "type": "FeatureCollection",
        "features": [
            current_station_to_feature(station, lon, lat, start_utc, value, dataset, now)
            for station, lon, lat, start_utc, value, dataset in rows
        ],
    }
