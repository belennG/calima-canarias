from datetime import date

from calima_api.models import Island, Station
from calima_api.routers.episode_measurements import daily_measurement_to_feature


def test_daily_measurement_to_feature_includes_day_and_value():
    station = Station(
        station_code="35019002",
        name="ARRECIFE",
        island=Island.LANZAROTE,
    )

    feature = daily_measurement_to_feature(
        station, longitude=-13.55, latitude=28.96, day=date(2020, 2, 22), value=1795.2
    )

    assert feature["geometry"] == {"type": "Point", "coordinates": [-13.55, 28.96]}
    assert feature["properties"]["station_code"] == "35019002"
    assert feature["properties"]["day"] == "2020-02-22"
    assert feature["properties"]["value"] == 1795.2
    assert feature["properties"]["island"] == "lanzarote"
