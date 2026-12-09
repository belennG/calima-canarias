"""Loads CAMS global forecasts (PM10, dust AOD) at each station's nearest grid cell.

CAMS download zips (see spikes/src/spikes/download_cams.py and ingestion/cams_download.py)
each hold one NetCDF file with pm10 (kg/m3) and duaod550 on a 0.4-degree lat/lon grid,
indexed by forecast_reference_time (the 00 UTC run date) and forecast_period (lead time,
0-72h in 3h steps). valid_time (reference_time + period) is the real-world moment the
forecast is about.

Interpolation: nearest grid cell, not bilinear - see docs/decisions.md. The islands are
small relative to the 0.4-degree grid, and a neighbouring cell can be open ocean;
bilinear would blend that unrelated cell in rather than improve accuracy.
"""

import glob
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import xarray as xr

from calima_api.ingestion.paths import DATA_DIR

CAMS_GLOB = str(DATA_DIR / "raw" / "cams" / "forecasts_3h" / "*.zip")

KG_PER_M3_TO_UG_PER_M3 = 1_000_000_000  # pm10 arrives in kg/m3, we store ug/m3


def forecast_files() -> list[str]:
    return sorted(glob.glob(CAMS_GLOB))


def open_forecast_dataset(zip_path: str) -> xr.Dataset:
    """Extracts and opens the single NetCDF file inside one CAMS download zip."""
    with TemporaryDirectory() as tmp_dir:
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(tmp_dir)
        [nc_file] = Path(tmp_dir).glob("*.nc")
        return xr.open_dataset(nc_file).load()  # load into memory before tmp_dir is removed


def extract_station_forecasts(
    dataset: xr.Dataset, station_code: str, latitude: float, longitude: float
) -> list[dict]:
    """One row per (run, lead time) at this station's nearest grid cell."""
    point = dataset.sel(latitude=latitude, longitude=longitude, method="nearest")
    rows = point[["pm10", "duaod550"]].to_dataframe().reset_index()

    return [
        {
            "station_code": station_code,
            "run_time": row.forecast_reference_time,
            "lead_time_hours": row.forecast_period // pd.Timedelta(hours=1),
            "valid_time": row.valid_time,
            "pm10_forecast_ugm3": row.pm10 * KG_PER_M3_TO_UG_PER_M3,
            "dust_aod_550": row.duaod550,
        }
        for row in rows.itertuples(index=False)
    ]
