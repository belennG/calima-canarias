"""Forecast verification metrics (bias, MAE, POD, FAR).

GET /verification: by lead time and by year, so model upgrades (CAMS changes version
about once a year) show up. GET /verification/by-cell and /by-cell-and-year: the same
metrics grouped by CAMS grid cell instead of station - several stations can share one
cell, so a per-station number would overstate CAMS's real resolution (see
docs/decisions.md).
"""

import math

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from calima_api.database import get_db
from calima_api.verification.metrics import (
    metrics_by_cell,
    metrics_by_cell_and_year,
    metrics_by_lead_time_and_year,
)

router = APIRouter()

# Each of these aggregates every measurement and CAMS forecast ever loaded (~5.4M + ~4M
# rows) - several seconds. The result only changes when someone re-runs ingestion or
# detection, which isn't scheduled yet, so caching it for the life of the process is safe
# for now. Known limitation: a server that stays up across a re-ingestion serves stale
# numbers until restarted - revisit once ingestion runs on a schedule.
_cached_metrics: list[dict] | None = None
_cached_metrics_by_cell: list[dict] | None = None
_cached_metrics_by_cell_and_year: list[dict] | None = None


def nan_to_none(value: float) -> float | None:
    """POD/FAR are NaN when a (lead_time, year) bucket has no real or predicted events
    (see verification/metrics.py) - NaN isn't valid JSON, so the API sends null instead,
    meaning exactly the same thing: no data for that bucket, not zero."""
    return None if math.isnan(value) else value


@router.get("/verification")
def verification(db: Session = Depends(get_db)) -> dict:
    global _cached_metrics
    if _cached_metrics is None:
        _cached_metrics = metrics_by_lead_time_and_year(db)

    return {
        "metrics": [
            {**row, "pod": nan_to_none(row["pod"]), "far": nan_to_none(row["far"])} for row in _cached_metrics
        ]
    }


@router.get("/verification/by-cell")
def verification_by_cell(db: Session = Depends(get_db)) -> dict:
    global _cached_metrics_by_cell
    if _cached_metrics_by_cell is None:
        _cached_metrics_by_cell = metrics_by_cell(db)

    return {
        "metrics": [
            {**row, "pod": nan_to_none(row["pod"]), "far": nan_to_none(row["far"])}
            for row in _cached_metrics_by_cell
        ]
    }


@router.get("/verification/by-cell-and-year")
def verification_by_cell_and_year(db: Session = Depends(get_db)) -> dict:
    global _cached_metrics_by_cell_and_year
    if _cached_metrics_by_cell_and_year is None:
        _cached_metrics_by_cell_and_year = metrics_by_cell_and_year(db)

    return {
        "metrics": [
            {**row, "pod": nan_to_none(row["pod"]), "far": nan_to_none(row["far"])}
            for row in _cached_metrics_by_cell_and_year
        ]
    }
