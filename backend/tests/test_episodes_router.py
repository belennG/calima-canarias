from datetime import date

from calima_api.models import DataStatus, Episode
from calima_api.routers.episodes import episode_to_dict


def test_episode_to_dict_includes_dates_peak_and_islands():
    episode = Episode(
        id=457,
        start_date=date(2020, 2, 22),
        end_date=date(2020, 2, 26),
        peak_value=1795.2,
        peak_station_code="35019002",
        definition_version="v1",
        data_status=DataStatus.CONFIRMED,
    )

    result = episode_to_dict(episode, islands=["fuerteventura", "lanzarote"])

    assert result["id"] == 457
    assert result["start_date"] == "2020-02-22"
    assert result["end_date"] == "2020-02-26"
    assert result["peak_value"] == 1795.2
    assert result["peak_station_code"] == "35019002"
    assert result["islands"] == ["fuerteventura", "lanzarote"]
    assert result["data_status"] == "confirmed"


def test_episode_to_dict_handles_an_episode_with_no_islands_yet():
    episode = Episode(
        id=1,
        start_date=date(2013, 1, 1),
        end_date=date(2013, 1, 1),
        peak_value=60.0,
        peak_station_code="35002001",
        definition_version="v1",
        data_status=DataStatus.CONFIRMED,
    )

    result = episode_to_dict(episode, islands=[])

    assert result["islands"] == []


def test_episode_to_dict_includes_each_islands_peak():
    episode = Episode(
        id=258,
        start_date=date(2020, 2, 22),
        end_date=date(2020, 2, 26),
        peak_value=1795.2,
        peak_station_code="35019002",
        definition_version="v1",
        data_status=DataStatus.CONFIRMED,
    )

    result = episode_to_dict(
        episode,
        islands=["gran_canaria", "tenerife"],
        island_peaks={"gran_canaria": 1795.2, "tenerife": 1399.7},
    )

    assert result["island_peaks"] == {"gran_canaria": 1795.2, "tenerife": 1399.7}


def test_episode_to_dict_gives_an_empty_island_peaks_when_none_are_stored_yet():
    episode = Episode(
        id=1,
        start_date=date(2013, 1, 1),
        end_date=date(2013, 1, 1),
        peak_value=60.0,
        peak_station_code="35002001",
        definition_version="v1",
        data_status=DataStatus.CONFIRMED,
    )

    assert episode_to_dict(episode, islands=["tenerife"])["island_peaks"] == {}
