import pandas as pd
import pytest
import xarray as xr

from calima_api.ingestion.cams import extract_station_forecasts


def _synthetic_dataset() -> xr.Dataset:
    """A 1-cell, 1-run, 1-lead-time dataset, just enough to test the extraction logic."""
    dims = ("forecast_period", "forecast_reference_time", "latitude", "longitude")
    return xr.Dataset(
        {
            "pm10": (dims, [[[[5e-8]]]]),  # 5e-8 kg/m3 -> 50 ug/m3
            "duaod550": (dims, [[[[0.3]]]]),
        },
        coords={
            "forecast_period": [pd.Timedelta(hours=48)],
            "forecast_reference_time": [pd.Timestamp("2020-02-20")],
            "latitude": [28.8],
            "longitude": [-13.6],
            "valid_time": (
                ("forecast_reference_time", "forecast_period"),
                [[pd.Timestamp("2020-02-22")]],
            ),
        },
    )


def test_extract_station_forecasts_converts_units_and_computes_lead_time():
    [row] = extract_station_forecasts(
        _synthetic_dataset(), station_code="35002001", latitude=28.96, longitude=-13.55
    )

    assert row["station_code"] == "35002001"
    assert row["run_time"] == pd.Timestamp("2020-02-20")
    assert row["lead_time_hours"] == 48
    assert row["valid_time"] == pd.Timestamp("2020-02-22")
    assert row["pm10_forecast_ugm3"] == pytest.approx(50.0)
    assert row["dust_aod_550"] == pytest.approx(0.3, abs=1e-6)


def test_extract_station_forecasts_picks_the_nearest_cell_not_the_exact_point():
    # 28.96/-13.55 is nearer to the single grid cell (28.8, -13.6) than to any other -
    # there is only one cell in this fixture, so this just confirms .sel(method="nearest")
    # doesn't error out when the station isn't exactly on a grid point.
    [row] = extract_station_forecasts(
        _synthetic_dataset(), station_code="35002001", latitude=28.96, longitude=-13.55
    )

    assert row["pm10_forecast_ugm3"] == 50.0
