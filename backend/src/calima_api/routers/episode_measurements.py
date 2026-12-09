"""GET /episodes/{id}/measurements: daily PM10 per station during one episode.

One GeoJSON Feature per (station, day) - not one Feature per station - so the frontend
map can animate it day by day with ArcGIS's Time Bar (`<arcgis-time-bar>`), which
expects a time field on every feature.

The daily means are the same ones episode detection uses (daily_means.py): a station-day
with too few valid hours is left off the map, as it was left out of the episode's peak.
"""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from calima_api.daily_means import daily_means_statement
from calima_api.database import get_db
from calima_api.models import Episode, EpisodeIsland, Station
from calima_api.routers.geojson import feature_collection, point_feature

router = APIRouter()


def daily_measurement_to_feature(
    station: Station, longitude: float, latitude: float, day: date, value: float
) -> dict:
    return point_feature(
        longitude,
        latitude,
        {
            "station_code": station.station_code,
            "name": station.name,
            "island": station.island.value,
            "day": day.isoformat(),
            "value": value,
        },
    )


@router.get("/episodes/{episode_id}/measurements")
def episode_measurements(episode_id: int, db: Session = Depends(get_db)) -> dict:
    episode = db.get(Episode, episode_id)
    if episode is None:
        raise HTTPException(status_code=404, detail="Episode not found")

    islands = db.execute(
        select(EpisodeIsland.island).where(EpisodeIsland.episode_id == episode_id)
    ).scalars().all()

    daily = daily_means_statement(episode.start_date, episode.end_date).subquery()
    rows = db.execute(
        select(
            Station,
            func.ST_X(Station.location),
            func.ST_Y(Station.location),
            daily.c.day,
            daily.c.daily_mean,
        )
        .join(daily, daily.c.station_code == Station.station_code)
        .where(Station.island.in_(islands))
    ).all()

    return feature_collection(
        [
            daily_measurement_to_feature(station, lon, lat, measured_day, value)
            for station, lon, lat, measured_day, value in rows
        ]
    )
