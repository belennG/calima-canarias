"""GET /episodes/{id}/measurements: daily PM10 per station during one episode.

One GeoJSON Feature per (station, day) - not one Feature per station - so the frontend
map can feed this straight into ArcGIS's TimeSlider widget, which expects a time field
on every feature to animate against.
"""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from calima_api.database import get_db
from calima_api.models import Episode, EpisodeIsland, Measurement, Station

router = APIRouter()


def daily_measurement_to_feature(
    station: Station, longitude: float, latitude: float, day: date, value: float
) -> dict:
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
        "properties": {
            "station_code": station.station_code,
            "name": station.name,
            "island": station.island.value,
            "day": day.isoformat(),
            "value": value,
        },
    }


@router.get("/episodes/{episode_id}/measurements")
def episode_measurements(episode_id: int, db: Session = Depends(get_db)) -> dict:
    episode = db.get(Episode, episode_id)
    if episode is None:
        raise HTTPException(status_code=404, detail="Episode not found")

    islands = db.execute(
        select(EpisodeIsland.island).where(EpisodeIsland.episode_id == episode_id)
    ).scalars().all()

    day = cast(Measurement.start_utc, Date)
    rows = db.execute(
        select(
            Station,
            func.ST_X(Station.location),
            func.ST_Y(Station.location),
            day.label("day"),
            func.avg(Measurement.value),
        )
        .join(Measurement, Measurement.station_code == Station.station_code)
        .where(Station.island.in_(islands))
        .where(day.between(episode.start_date, episode.end_date))
        .where(Measurement.value.is_not(None))
        .group_by(Station.station_code, day)
    ).all()

    return {
        "type": "FeatureCollection",
        "features": [
            daily_measurement_to_feature(station, lon, lat, measured_day, value)
            for station, lon, lat, measured_day, value in rows
        ],
    }
