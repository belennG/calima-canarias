"""Forecast verification: how well CAMS predicted what stations actually measured.

Compares at daily-mean granularity, not hourly - see docs/decisions.md (same reasoning
as the nearest-vs-bilinear choice: a 44km grid cell isn't trying to predict one specific
hour at one exact point, so comparing single hours would judge CAMS on something it
never claimed to resolve).

A "lead_time_hours" bucket (24/48/72) is the 8 three-hourly forecast points that cover
one full day, starting at that lead time from the run (e.g. 24h bucket = lead times
24,27,...,45 - the day right after the run). The 72h bucket only has 1 of those 8
points, because CAMS is only downloaded out to a 72h lead (see docs/decisions.md) - its
numbers rest on much less data than the 24h/48h buckets, documented rather than hidden.

PM10_EVENT_THRESHOLD matches the episode definition's own threshold (50 ug/m3), so
"did CAMS call a dust day correctly" (POD/FAR) uses the same definition of "dust day"
as the rest of the project - not a second, different threshold invented just for this.
"""

from collections import defaultdict
from datetime import date

from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from calima_api.models import CamsForecast, Measurement

PM10_EVENT_THRESHOLD = 50.0
LEAD_TIMES_TO_REPORT = [24, 48, 72]
MIN_VALID_HOURS = 18  # same daily-mean coverage rule as episode detection

Row = tuple[str, date, float, float]  # station_code, day, forecast, observed


def daily_forecast_means(session: Session, lead_time_hours: int) -> dict[tuple[str, date], float]:
    """CAMS's daily-mean forecast per (station, day), averaging the 8 three-hourly
    points (lead_time_hours to lead_time_hours+21) that cover that day."""
    day = cast(CamsForecast.valid_time, Date)
    statement = (
        select(CamsForecast.station_code, day.label("day"), func.avg(CamsForecast.pm10_forecast_ugm3))
        .where(CamsForecast.lead_time_hours.between(lead_time_hours, lead_time_hours + 21))
        .group_by(CamsForecast.station_code, day)
    )
    return {(station_code, day): forecast for station_code, day, forecast in session.execute(statement).all()}


def daily_observed_means(session: Session) -> dict[tuple[str, date], float]:
    """Measured daily mean per (station, day), only days with >= MIN_VALID_HOURS valid readings."""
    day = cast(Measurement.start_utc, Date)
    statement = (
        select(Measurement.station_code, day.label("day"), func.avg(Measurement.value))
        .where(Measurement.value.is_not(None))
        .group_by(Measurement.station_code, day)
        .having(func.count(Measurement.value) >= MIN_VALID_HOURS)
    )
    return {(station_code, day): mean for station_code, day, mean in session.execute(statement).all()}


def daily_forecast_vs_observed(
    forecasts: dict[tuple[str, date], float], observed: dict[tuple[str, date], float]
) -> list[Row]:
    """(station_code, day, forecast, observed) for every day both sides have data for.

    Takes already-queried dicts rather than a session, so callers that need this for
    several lead times (metrics_by_lead_time_and_year) query daily_observed_means once
    and reuse it, instead of re-running an aggregate over every measurement ever taken
    once per lead time - that redundant re-querying was the entire reason this endpoint
    took 14s to respond instead of ~5s (see docs/decisions.md).
    """
    return [
        (station_code, day, forecast, observed[(station_code, day)])
        for (station_code, day), forecast in forecasts.items()
        if (station_code, day) in observed
    ]


def bias(rows: list[Row]) -> float:
    """Average of (forecast - observed). Positive = CAMS overpredicts on average."""
    return sum(forecast - observed for _, _, forecast, observed in rows) / len(rows)


def mean_absolute_error(rows: list[Row]) -> float:
    """Average of |forecast - observed|. Typical size of the error, direction ignored."""
    return sum(abs(forecast - observed) for _, _, forecast, observed in rows) / len(rows)


def probability_of_detection(rows: list[Row]) -> float:
    """Of the days PM10_EVENT_THRESHOLD was really exceeded, the fraction CAMS predicted too."""
    observed_events = [row for row in rows if row[3] > PM10_EVENT_THRESHOLD]
    if not observed_events:
        return float("nan")
    hits = [row for row in observed_events if row[2] > PM10_EVENT_THRESHOLD]
    return len(hits) / len(observed_events)


def false_alarm_ratio(rows: list[Row]) -> float:
    """Of the days CAMS predicted an exceedance, the fraction that did not really happen."""
    predicted_events = [row for row in rows if row[2] > PM10_EVENT_THRESHOLD]
    if not predicted_events:
        return float("nan")
    false_alarms = [row for row in predicted_events if row[3] <= PM10_EVENT_THRESHOLD]
    return len(false_alarms) / len(predicted_events)


def metrics_by_lead_time_and_year(session: Session) -> list[dict]:
    """One row per (lead_time_hours, year): bias, MAE, POD, FAR - what the Forecast
    accuracy page needs (report per year, since CAMS upgrades its model about once a year)."""
    observed = daily_observed_means(session)

    results = []
    for lead_time_hours in LEAD_TIMES_TO_REPORT:
        forecasts = daily_forecast_means(session, lead_time_hours)
        rows = daily_forecast_vs_observed(forecasts, observed)
        rows_by_year: dict[int, list[Row]] = defaultdict(list)
        for row in rows:
            rows_by_year[row[1].year].append(row)

        for year, year_rows in sorted(rows_by_year.items()):
            results.append(
                {
                    "lead_time_hours": lead_time_hours,
                    "year": year,
                    "bias": bias(year_rows),
                    "mae": mean_absolute_error(year_rows),
                    "pod": probability_of_detection(year_rows),
                    "far": false_alarm_ratio(year_rows),
                    "n": len(year_rows),
                }
            )
    return results
