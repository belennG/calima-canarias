"""GET /verification: forecast verification metrics (bias, MAE, POD, FAR), by lead time
and by year, so model upgrades (CAMS changes version about once a year) show up.
"""

import math

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from calima_api.database import get_db
from calima_api.verification.metrics import metrics_by_lead_time_and_year

router = APIRouter()


def nan_to_none(value: float) -> float | None:
    """POD/FAR are NaN when a (lead_time, year) bucket has no real or predicted events
    (see verification/metrics.py) - NaN isn't valid JSON, so the API sends null instead,
    meaning exactly the same thing: no data for that bucket, not zero."""
    return None if math.isnan(value) else value


@router.get("/verification")
def verification(db: Session = Depends(get_db)) -> dict:
    metrics = metrics_by_lead_time_and_year(db)
    return {
        "metrics": [
            {**row, "pod": nan_to_none(row["pod"]), "far": nan_to_none(row["far"])} for row in metrics
        ]
    }
