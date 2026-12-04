from datetime import datetime, timedelta

import pandas as pd

from calima_api.ingestion.measurements import (
    measurement_rows,
    rows_for_known_stations,
    rows_since_latest_stored,
)
from calima_api.models import Dataset


def _df(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows)


def test_measurement_rows_extracts_station_code_and_tags_the_given_dataset():
    df = _df(
        [
            {"Samplingpoint": "ES/SP_38006002_10_46", "Start": pd.Timestamp("2013-01-01 01:00:00"), "Value": 8, "Validity": 1},
        ]
    )

    [row] = measurement_rows(df, Dataset.VERIFIED)

    assert row["station_code"] == "38006002"
    assert row["start_utc"] == pd.Timestamp("2013-01-01 01:00:00")
    assert row["value"] == 8.0
    assert row["validity"] == 1
    assert row["dataset"] == Dataset.VERIFIED


def test_measurement_rows_tags_up_to_date_rows_up_to_date():
    df = _df(
        [
            {"Samplingpoint": "ES/SP_38006002_10_46", "Start": pd.Timestamp("2026-11-25 17:00:00"), "Value": 22, "Validity": 1},
        ]
    )

    [row] = measurement_rows(df, Dataset.UP_TO_DATE)

    assert row["dataset"] == Dataset.UP_TO_DATE


def test_measurement_rows_turns_invalid_sentinel_into_null_value():
    df = _df(
        [
            {"Samplingpoint": "ES/SP_38006002_10_46", "Start": pd.Timestamp("2017-02-10 12:00:00"), "Value": -999, "Validity": -1},
        ]
    )

    [row] = measurement_rows(df, Dataset.VERIFIED)

    assert row["value"] is None
    assert row["validity"] == -1


def test_measurement_rows_handles_multiple_hours():
    df = _df(
        [
            {"Samplingpoint": "ES/SP_35016010_10_49", "Start": pd.Timestamp("2020-02-22 00:00:00"), "Value": 12, "Validity": 1},
            {"Samplingpoint": "ES/SP_35016010_10_49", "Start": pd.Timestamp("2020-02-22 01:00:00"), "Value": 55, "Validity": 1},
        ]
    )

    rows = measurement_rows(df, Dataset.VERIFIED)

    assert [row["value"] for row in rows] == [12.0, 55.0]
    assert all(row["station_code"] == "35016010" for row in rows)


def test_rows_for_known_stations_drops_rows_for_unknown_station_codes():
    rows = [
        {"station_code": "35016010", "value": 12.0},
        {"station_code": "35016015", "value": 9.0},
    ]

    kept = rows_for_known_stations(rows, known_station_codes={"35016010"})

    assert kept == [{"station_code": "35016010", "value": 12.0}]


def test_rows_for_known_stations_keeps_everything_when_all_known():
    rows = [{"station_code": "35016010", "value": 12.0}]

    kept = rows_for_known_stations(rows, known_station_codes={"35016010"})

    assert kept == rows


def _row(station_code: str, start: str) -> dict:
    return {"station_code": station_code, "start_utc": pd.Timestamp(start)}


def test_rows_since_latest_stored_keeps_only_rows_inside_the_safety_margin():
    rows = [
        _row("38006002", "2026-12-01 10:00:00"),  # 3 days before latest: dropped
        _row("38006002", "2026-12-02 12:00:00"),  # exactly latest - 48 h: kept
        _row("38006002", "2026-12-04 12:00:00"),  # the latest stored hour itself: kept
        _row("38006002", "2026-12-04 13:00:00"),  # new hour: kept
    ]
    latest = {"38006002": datetime(2026, 12, 4, 12)}

    kept = rows_since_latest_stored(rows, latest, margin=timedelta(hours=48))

    assert [row["start_utc"] for row in kept] == [
        pd.Timestamp("2026-12-02 12:00:00"),
        pd.Timestamp("2026-12-04 12:00:00"),
        pd.Timestamp("2026-12-04 13:00:00"),
    ]


def test_rows_since_latest_stored_keeps_every_row_for_a_station_with_nothing_stored():
    rows = [_row("35002001", "2026-01-01 00:00:00"), _row("35002001", "2026-12-04 13:00:00")]

    assert rows_since_latest_stored(rows, latest_by_station={}) == rows
