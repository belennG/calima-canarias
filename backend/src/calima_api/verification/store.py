"""Stored verification metrics: computed once a day, read by the API (see models.py)."""

import math
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from calima_api.models import VerificationResult
from calima_api.verification.metrics import (
    metrics_by_cell,
    metrics_by_cell_and_year,
    metrics_by_lead_time_and_year,
)

METRIC_SETS: dict[str, Callable[[Session], list[dict]]] = {
    "by_lead_time_and_year": metrics_by_lead_time_and_year,
    "by_cell": metrics_by_cell,
    "by_cell_and_year": metrics_by_cell_and_year,
}


def nan_to_none(value: float) -> float | None:
    """POD/FAR are NaN when a bucket has no real or predicted events (see metrics.py).
    NaN isn't valid JSON, so it is stored and sent as null, which means the same thing:
    no data for that bucket, not zero."""
    return None if math.isnan(value) else value


def json_safe(rows: list[dict]) -> list[dict]:
    return [{**row, "pod": nan_to_none(row["pod"]), "far": nan_to_none(row["far"])} for row in rows]


def compute_and_store(session: Session, name: str) -> list[dict]:
    rows = json_safe(METRIC_SETS[name](session))
    session.merge(VerificationResult(name=name, computed_at=datetime.now(UTC).replace(tzinfo=None), rows=rows))
    session.commit()
    return rows


def compute_and_store_all(session: Session) -> None:
    for name in METRIC_SETS:
        compute_and_store(session, name)


def stored_metrics(session: Session, name: str) -> list[dict]:
    """The stored set, or, the first time it is asked for, computed and stored now."""
    result = session.get(VerificationResult, name)
    if result is None:
        return compute_and_store(session, name)
    return result.rows
