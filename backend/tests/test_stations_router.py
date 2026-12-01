from datetime import datetime

from calima_api.models import Dataset, Island, Station, StationArea, StationType
from calima_api.routers.stations import current_station_to_feature, pm10_level, station_to_feature


def test_station_to_feature_includes_coordinates_and_properties():
    station = Station(
        station_code="35002001",
        eea_code="ES1745A",
        name="AGÜIMES",
        island=Island.GRAN_CANARIA,
        altitude_m=150.0,
        station_type=StationType.BACKGROUND,
        station_area=StationArea.RURAL_REGIONAL,
    )

    feature = station_to_feature(station, longitude=-15.445028, latitude=27.897639)

    assert feature["geometry"] == {"type": "Point", "coordinates": [-15.445028, 27.897639]}
    assert feature["properties"]["station_code"] == "35002001"
    assert feature["properties"]["island"] == "gran_canaria"
    assert feature["properties"]["station_type"] == "background"


def test_station_to_feature_handles_missing_optional_fields():
    station = Station(
        station_code="35002003",
        eea_code=None,
        name="35002003",
        island=Island.GRAN_CANARIA,
        altitude_m=None,
        station_type=None,
        station_area=None,
    )

    feature = station_to_feature(station, longitude=-15.445, latitude=27.905)

    assert feature["properties"]["eea_code"] is None
    assert feature["properties"]["station_type"] is None
    assert feature["properties"]["station_area"] is None


def test_current_station_to_feature_includes_the_reading_and_its_dataset():
    station = Station(
        station_code="35002001",
        eea_code="ES1745A",
        name="AGÜIMES",
        island=Island.GRAN_CANARIA,
        altitude_m=150.0,
        station_type=StationType.BACKGROUND,
        station_area=StationArea.RURAL_REGIONAL,
    )

    feature = current_station_to_feature(
        station,
        longitude=-15.445028,
        latitude=27.897639,
        start_utc=datetime(2026, 11, 29, 14, 0),
        value=22.0,
        dataset=Dataset.UP_TO_DATE,
        now=datetime(2026, 11, 29, 15, 0),
    )

    assert feature["geometry"] == {"type": "Point", "coordinates": [-15.445028, 27.897639]}
    assert feature["properties"]["start_utc"] == "2026-11-29T14:00:00"
    assert feature["properties"]["start_utc_label"] == "29/11/2026, 14:00"
    assert feature["properties"]["value"] == 22.0
    assert feature["properties"]["dataset"] == "up_to_date"
    assert feature["properties"]["level"] == "moderado"
    assert feature["properties"]["stale"] == 0


def test_current_station_to_feature_flags_a_reading_older_than_seven_days_as_stale():
    station = Station(
        station_code="35019002",
        eea_code="ES1741A",
        name="ES1741A",
        island=Island.GRAN_CANARIA,
        altitude_m=None,
        station_type=None,
        station_area=None,
    )

    feature = current_station_to_feature(
        station,
        longitude=-15.5,
        latitude=28.1,
        start_utc=datetime(2021, 8, 24),
        value=47.0,
        dataset=Dataset.VERIFIED,
        now=datetime(2026, 11, 29, 15, 0),
    )

    assert feature["properties"]["stale"] == 1


def test_pm10_level_matches_the_now_page_color_scale_boundaries():
    assert pm10_level(0) == "bajo"
    assert pm10_level(19.9) == "bajo"
    assert pm10_level(20) == "moderado"
    assert pm10_level(44.9) == "moderado"
    assert pm10_level(45) == "elevado (cerca del límite diario de la UE)"
    assert pm10_level(49.9) == "elevado (cerca del límite diario de la UE)"
    assert pm10_level(50) == "alto (supera el límite diario de la UE)"
    assert pm10_level(200) == "alto (supera el límite diario de la UE)"
