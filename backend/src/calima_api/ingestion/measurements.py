"""Builds the rows for the measurements table from EEA PM10 archives: the *verified*
historical one, and the *up-to-date* (unverified, near-real-time) one.

data/raw/eea_pm10/*.parquet is the EEA's verified dataset (see CLAUDE.md) - checked
across all 121 local files, the EEA's own `Verification` column is always 1.

data/raw/eea_pm10_utd/*.parquet is the up-to-date dataset (`dataset: 1` in the EEA
download API - see spikes/05_eea_up_to_date.ipynb and spikes/src/spikes/download_eea_utd.py),
where every row's `Verification` column is 3 (not yet verified) - which is why the caller
tags the dataset explicitly instead of ingestion trusting that column.
"""

import glob
from pathlib import Path

import pandas as pd

from calima_api.models import Dataset

REPO_ROOT = Path(__file__).resolve().parents[4]
VERIFIED_GLOB = str(REPO_ROOT / "data" / "raw" / "eea_pm10" / "*.parquet")
UP_TO_DATE_GLOB = str(REPO_ROOT / "data" / "raw" / "eea_pm10_utd" / "*.parquet")

# EEA flags a reading as invalid (Validity == -1) and stores the sentinel -999 in Value
# instead of a real number. Loading -999 as a real ug/m3 reading would poison any mean or
# threshold calculation downstream - store NULL instead (see docs/decisions.md).
INVALID_VALIDITY = -1


def measurement_files(glob_pattern: str) -> list[str]:
    return sorted(glob.glob(glob_pattern))


def measurement_rows(df: pd.DataFrame, dataset: Dataset) -> list[dict]:
    """One station's raw EEA rows, transformed into rows ready to upsert.

    df must have the columns Samplingpoint, Start, Value, Validity - all rows are
    expected to share the same Samplingpoint (one parquet file = one station).
    """
    station_code = df["Samplingpoint"].str.extract(r"SP_(\d+)_")[0].iloc[0]

    return [
        {
            "station_code": station_code,
            "start_utc": row.Start,
            "value": float(row.Value) if row.Validity != INVALID_VALIDITY else None,
            "validity": int(row.Validity),
            "dataset": dataset,
        }
        for row in df.itertuples(index=False)
    ]


def read_measurement_file(parquet_file: str, dataset: Dataset) -> list[dict]:
    df = pd.read_parquet(parquet_file, columns=["Samplingpoint", "Start", "Value", "Validity"])
    return measurement_rows(df, dataset)


def rows_for_known_stations(rows: list[dict], known_station_codes: set[str]) -> list[dict]:
    """Drops any row whose station_code is not in known_station_codes.

    The up-to-date feed can return a station our `stations` table has no metadata for
    yet (no coordinates to place it on a map) - see docs/decisions.md.
    """
    return [row for row in rows if row["station_code"] in known_station_codes]
