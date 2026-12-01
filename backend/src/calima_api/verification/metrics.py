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

from calima_api.models import CamsForecast, Measurement, Station

PM10_EVENT_THRESHOLD = 50.0
LEAD_TIMES_TO_REPORT = [24, 48, 72]
MIN_VALID_HOURS = 18  # same daily-mean coverage rule as episode detection

# CAMS's own grid spacing (see ingestion/cams.py) - the same 0.4-degree points its nearest
# grid cell lookup picks from, confirmed against a downloaded NetCDF file's own coordinate
# values (27.2, 27.6, 28.0... all exact multiples of 0.4).
CAMS_GRID_DEGREES = 0.4

Row = tuple[str, date, float, float]  # station_code, day, forecast, observed
Cell = tuple[float, float]  # (grid_latitude, grid_longitude), rounded to the CAMS grid
CellRow = tuple[Cell, date, float, float]  # cell, day, forecast, observed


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
    and reuse it across all of them, instead of re-running an aggregate over every
    measurement ever taken once per lead time.
    """
    return [
        (station_code, day, forecast, observed[(station_code, day)])
        for (station_code, day), forecast in forecasts.items()
        if (station_code, day) in observed
    ]


def round_to_cams_grid(value: float) -> float:
    """Nearest CAMS grid line to a coordinate, along one axis.

    round(..., 1): CAMS_GRID_DEGREES steps never need more than 1 decimal digit (0.4,
    0.8, 1.2...) - without it, two stations in the same cell could compute cell
    coordinates that differ by float noise (-15.6 vs -15.600000000000001) and never
    compare equal, silently defeating cells_to_stations/group_rows_by_cell.
    """
    return round(round(value / CAMS_GRID_DEGREES) * CAMS_GRID_DEGREES, 1)


def station_cells(session: Session) -> dict[str, Cell]:
    """Each station's CAMS grid cell, computed from its own coordinates rather than
    stored per forecast row - the same 0.4-degree point xarray's nearest-neighbour
    lookup already picked for it when extract_station_forecasts ran (see
    ingestion/cams.py), so two stations in the same cell always share one CAMS forecast.
    """
    rows = session.execute(select(Station.station_code, func.ST_Y(Station.location), func.ST_X(Station.location))).all()
    return {
        station_code: (round_to_cams_grid(latitude), round_to_cams_grid(longitude))
        for station_code, latitude, longitude in rows
    }


def cells_to_stations(cells: dict[str, Cell]) -> dict[Cell, list[str]]:
    """Inverse of station_cells: every station sharing each CAMS grid cell."""
    grouped: dict[Cell, list[str]] = defaultdict(list)
    for station_code, cell in cells.items():
        grouped[cell].append(station_code)
    return grouped


def group_rows_by_cell(rows: list[Row], cells: dict[str, Cell]) -> list[CellRow]:
    """Collapses station-day rows onto their shared CAMS grid cell: forecast and observed
    both become the mean across the stations in that cell for that day. Forecast is
    expected to already be identical across those stations (same nearest grid cell), so
    averaging it is a defensive no-op rather than something that changes its meaning.
    """
    pairs_by_cell_and_day: dict[tuple[Cell, date], list[tuple[float, float]]] = defaultdict(list)
    for station_code, day, forecast, observed in rows:
        pairs_by_cell_and_day[(cells[station_code], day)].append((forecast, observed))

    return [
        (
            cell,
            day,
            sum(forecast for forecast, _ in pairs) / len(pairs),
            sum(observed for _, observed in pairs) / len(pairs),
        )
        for (cell, day), pairs in pairs_by_cell_and_day.items()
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


def metrics_by_cell(session: Session) -> list[dict]:
    """One row per (cell, lead_time_hours): bias, MAE, POD, FAR for the stations sharing
    that CAMS grid cell, aggregated across every year - not broken out per station, since
    stations in the same cell were given the exact same forecast (see docs/decisions.md on
    why a per-station number would overstate CAMS's real resolution).
    """
    cells = station_cells(session)
    stations_by_cell = cells_to_stations(cells)
    observed = daily_observed_means(session)

    results = []
    for lead_time_hours in LEAD_TIMES_TO_REPORT:
        forecasts = daily_forecast_means(session, lead_time_hours)
        rows = daily_forecast_vs_observed(forecasts, observed)
        cell_rows = group_rows_by_cell(rows, cells)

        rows_by_cell: dict[Cell, list[CellRow]] = defaultdict(list)
        for row in cell_rows:
            rows_by_cell[row[0]].append(row)

        for cell, cell_rows_for_lead_time in sorted(rows_by_cell.items()):
            results.append(
                {
                    "cell_latitude": cell[0],
                    "cell_longitude": cell[1],
                    "station_codes": sorted(stations_by_cell[cell]),
                    "lead_time_hours": lead_time_hours,
                    "bias": bias(cell_rows_for_lead_time),
                    "mae": mean_absolute_error(cell_rows_for_lead_time),
                    "pod": probability_of_detection(cell_rows_for_lead_time),
                    "far": false_alarm_ratio(cell_rows_for_lead_time),
                    "n": len(cell_rows_for_lead_time),
                }
            )
    return results


def metrics_by_cell_and_year(session: Session) -> list[dict]:
    """Same as metrics_by_cell, but also split by year - sees whether a cell's accuracy
    moved over time, at the cost of a smaller, noisier sample behind each number (a
    cell's days get split across ~11 years instead of counted all together)."""
    cells = station_cells(session)
    stations_by_cell = cells_to_stations(cells)
    observed = daily_observed_means(session)

    results = []
    for lead_time_hours in LEAD_TIMES_TO_REPORT:
        forecasts = daily_forecast_means(session, lead_time_hours)
        rows = daily_forecast_vs_observed(forecasts, observed)
        cell_rows = group_rows_by_cell(rows, cells)

        rows_by_cell_and_year: dict[tuple[Cell, int], list[CellRow]] = defaultdict(list)
        for row in cell_rows:
            rows_by_cell_and_year[(row[0], row[1].year)].append(row)

        for (cell, year), year_rows in sorted(rows_by_cell_and_year.items()):
            results.append(
                {
                    "cell_latitude": cell[0],
                    "cell_longitude": cell[1],
                    "station_codes": sorted(stations_by_cell[cell]),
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
