"""Daily mean PM10 per station: the one rule that turns hourly readings into days.

Episode detection, forecast verification and the episode map all use it, so a "day" and
a "calima day" mean the same thing everywhere in the project.
"""

from datetime import date

from sqlalchemy import Date, Select, cast, func, select

from calima_api.models import Measurement

# A station's day counts only with at least this many valid hourly readings: 75% of 24,
# the EU's usual daily data-capture requirement. A mean of two or three hours is not a day.
MIN_VALID_HOURS = 18

# The EU daily limit for PM10, in ug/m3. A day above it is a "calima day" for episode
# detection and an "event" for the forecast's hit rate (POD) and false alarms (FAR).
PM10_DAILY_LIMIT = 50.0


def daily_means_statement(first_day: date | None = None, last_day: date | None = None) -> Select:
    """(station_code, day, daily_mean) for every station-day with at least MIN_VALID_HOURS
    valid readings, optionally only from first_day to last_day (both included)."""
    day = cast(Measurement.start_utc, Date)
    statement = (
        select(Measurement.station_code, day.label("day"), func.avg(Measurement.value).label("daily_mean"))
        .where(Measurement.value.is_not(None))
        .group_by(Measurement.station_code, day)
        .having(func.count(Measurement.value) >= MIN_VALID_HOURS)
    )
    if first_day is not None:
        statement = statement.where(day >= first_day)
    if last_day is not None:
        statement = statement.where(day <= last_day)
    return statement
