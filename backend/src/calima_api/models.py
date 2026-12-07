"""SQLAlchemy models, matching the tables agreed on in docs/decisions.md."""

from datetime import date, datetime
from enum import Enum

from geoalchemy2 import Geometry, WKBElement
from sqlalchemy import ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Island(str, Enum):
    TENERIFE = "tenerife"
    GRAN_CANARIA = "gran_canaria"
    LA_PALMA = "la_palma"
    LA_GOMERA = "la_gomera"
    EL_HIERRO = "el_hierro"
    LANZAROTE = "lanzarote"
    FUERTEVENTURA = "fuerteventura"


class StationType(str, Enum):
    """EEA's AirQualityStationType. 4 of the 60 Canarias sampling points have none recorded."""

    INDUSTRIAL = "industrial"
    TRAFFIC = "traffic"
    BACKGROUND = "background"


class StationArea(str, Enum):
    """EEA's AirQualityStationArea. Every Canarias sampling point has one."""

    URBAN = "urban"
    SUBURBAN = "suburban"
    RURAL_REGIONAL = "rural-regional"
    RURAL_NEARCITY = "rural-nearcity"


class Dataset(str, Enum):
    VERIFIED = "verified"
    UP_TO_DATE = "up_to_date"


class DataStatus(str, Enum):
    PROVISIONAL = "provisional"
    CONFIRMED = "confirmed"


class DustType(str, Enum):
    AFRICAN = "african"
    BIOMASS_BURNING = "biomass_burning"
    EUROPEAN_SULFATE = "european_sulfate"


class Station(Base):
    __tablename__ = "stations"

    station_code: Mapped[str] = mapped_column(primary_key=True)
    eea_code: Mapped[str | None]
    name: Mapped[str]
    island: Mapped[Island]
    altitude_m: Mapped[float | None]
    station_type: Mapped[StationType | None]
    station_area: Mapped[StationArea | None]
    location: Mapped[WKBElement] = mapped_column(Geometry(geometry_type="POINT", srid=4326))


class Measurement(Base):
    """One row per station per hour. (station_code, start_utc) is the natural key."""

    __tablename__ = "measurements"

    station_code: Mapped[str] = mapped_column(ForeignKey("stations.station_code"), primary_key=True)
    start_utc: Mapped[datetime] = mapped_column(primary_key=True)
    value: Mapped[float | None]
    validity: Mapped[int]
    dataset: Mapped[Dataset]

    __table_args__ = (
        # Supports "each station's latest reading" (GET /stations/current) with an
        # index-only scan per station instead of a full-table GROUP BY - the primary key
        # alone doesn't help there, since it doesn't exclude NULL `value` rows.
        Index(
            "ix_measurements_station_latest_valid",
            "station_code",
            text("start_utc DESC"),
            postgresql_where=text("value IS NOT NULL"),
        ),
    )


class Episode(Base):
    """One calima episode detected by our own definition (see docs/decisions.md)."""

    __tablename__ = "episodes"

    id: Mapped[int] = mapped_column(primary_key=True)
    start_date: Mapped[date]
    end_date: Mapped[date]
    peak_value: Mapped[float]
    peak_station_code: Mapped[str] = mapped_column(ForeignKey("stations.station_code"))
    definition_version: Mapped[str]
    data_status: Mapped[DataStatus]


class OfficialEpisode(Base):
    """Hand-entered rows from the MITECO/CSIC annual reports, to validate our own detection."""

    __tablename__ = "official_episodes"

    id: Mapped[int] = mapped_column(primary_key=True)
    region: Mapped[str]  # always "CANARIAS" for the MVP, see docs/decisions.md
    dust_type: Mapped[DustType]
    start_date: Mapped[date]
    end_date: Mapped[date]
    source_report: Mapped[str]


class CamsForecast(Base):
    """One CAMS forecast value at a station, for one run and one lead time.

    (station_code, run_time, lead_time_hours) is the natural key, the same idea as
    measurements: together they identify one forecast value, with no row implying
    another. pm10_forecast_ugm3 is already converted from the raw kg/m3 CAMS gives us.
    """

    __tablename__ = "cams_forecasts"

    station_code: Mapped[str] = mapped_column(ForeignKey("stations.station_code"), primary_key=True)
    run_time: Mapped[datetime] = mapped_column(primary_key=True)
    lead_time_hours: Mapped[int] = mapped_column(primary_key=True)
    valid_time: Mapped[datetime]
    pm10_forecast_ugm3: Mapped[float]
    dust_aod_550: Mapped[float]


class EpisodeIsland(Base):
    """One row per island an episode affected, with that island's own date range. (episode_id, island) is the natural key."""

    __tablename__ = "episode_islands"

    episode_id: Mapped[int] = mapped_column(ForeignKey("episodes.id"), primary_key=True)
    island: Mapped[Island] = mapped_column(primary_key=True)
    start_date: Mapped[date]
    end_date: Mapped[date]
    # The highest daily mean PM10 at any station on this island, within this island's
    # dates. Set by detection; null only on rows saved before this column existed.
    peak_value: Mapped[float | None]


class VerificationResult(Base):
    """One set of forecast verification metrics, as the API serves it.

    Computing them reads every measurement and CAMS forecast (millions of rows, ~20 s on
    the droplet), so the CAMS cron job computes them once a day, after the new forecasts
    are in, and the API only reads this table.
    """

    __tablename__ = "verification_results"

    name: Mapped[str] = mapped_column(primary_key=True)  # e.g. "by_lead_time_and_year"
    computed_at: Mapped[datetime]
    rows: Mapped[list[dict]] = mapped_column(JSONB)

