"""Forecast verification metrics (bias, MAE, POD, FAR).

GET /verification: by lead time and by year, so model upgrades (CAMS changes version
about once a year) show up. GET /verification/by-cell and /by-cell-and-year: the same
metrics grouped by CAMS grid cell instead of station - several stations can share one
cell, so a per-station number would overstate CAMS's real resolution (see
docs/decisions.md).
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from calima_api.database import get_db
from calima_api.verification.store import stored_metrics

router = APIRouter()

# Each set is computed once a day by the CAMS cron job (`calima-ingest
# compute-verification`) and stored, because computing it reads millions of rows.


@router.get("/verification")
def verification(db: Session = Depends(get_db)) -> dict:
    return {"metrics": stored_metrics(db, "by_lead_time_and_year")}


@router.get("/verification/by-cell")
def verification_by_cell(db: Session = Depends(get_db)) -> dict:
    return {"metrics": stored_metrics(db, "by_cell")}


@router.get("/verification/by-cell-and-year")
def verification_by_cell_and_year(db: Session = Depends(get_db)) -> dict:
    return {"metrics": stored_metrics(db, "by_cell_and_year")}
