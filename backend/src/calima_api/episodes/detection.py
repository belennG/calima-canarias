"""Episode detection v1 (see docs/decisions.md).

A day qualifies for an island when N or more of that island's stations have a daily mean
PM10 above PM10_THRESHOLD (N = at least half the island's stations, rounded up, never
below 1 - see the "episode_islands" decision in docs/decisions.md for why, and for El
Hierro's single-station edge case).

A real dust mass can cross from one island to a neighbouring one over a few days, so
qualifying (island, day) pairs are merged into one episode whenever they are connected
through a chain of same-island-consecutive-day or neighbouring-island-adjacent-day steps
(a connected-components problem). "Neighbouring" is derived from the island centroid
distances already used for nearest_island() in ingestion/stations.py, not a hand-written
list of island pairs - this is a modelling simplification (we cannot track the real
physical air mass), documented as a known limitation, not hidden in the code.
"""

import math
from collections import defaultdict
from datetime import date, timedelta
from itertools import combinations

from sqlalchemy import Date, cast, delete, func, select
from sqlalchemy.orm import Session

from calima_api.ingestion.stations import ISLAND_CENTROIDS
from calima_api.models import (
    Dataset,
    DataStatus,
    Episode,
    EpisodeIsland,
    Island,
    Measurement,
    Station,
)

MIN_VALID_HOURS = 18  # 75% of 24, the EU's usual daily data-capture requirement
PM10_THRESHOLD = 50.0  # EU daily limit, ug/m3
DEFINITION_VERSION = "v1"

# Islands within this distance are treated as neighbours for episode merging - chosen
# from the real centroid distances (see docs/decisions.md): every pair under ~164 km,
# then a clear jump to 226 km+, so 180 km is the natural cutoff between the two groups.
ISLAND_ADJACENCY_KM = 180


def daily_means(session: Session) -> list[tuple[Island, str, date, float, int]]:
    """Daily mean PM10 per station, for days with at least MIN_VALID_HOURS valid readings."""
    day = cast(Measurement.start_utc, Date)
    statement = (
        select(
            Station.island,
            Measurement.station_code,
            day.label("day"),
            func.avg(Measurement.value).label("daily_mean"),
            func.count(Measurement.value).label("valid_hours"),
        )
        .join(Station, Station.station_code == Measurement.station_code)
        .where(Measurement.value.is_not(None))
        .group_by(Station.island, Measurement.station_code, day)
        .having(func.count(Measurement.value) >= MIN_VALID_HOURS)
    )
    return [tuple(row) for row in session.execute(statement).all()]


def unverified_island_days(session: Session) -> set[tuple[Island, date]]:
    """Island-days with at least one reading from the EEA's up_to_date dataset.

    up_to_date readings have not been validated by the EEA yet, and the verified dataset
    replaces them about a year later. An episode that uses any of them can still change.
    """
    day = cast(Measurement.start_utc, Date)
    statement = (
        select(Station.island, day)
        .join(Station, Station.station_code == Measurement.station_code)
        .where(Measurement.value.is_not(None), Measurement.dataset == Dataset.UP_TO_DATE)
        .distinct()
    )
    return {tuple(row) for row in session.execute(statement).all()}


def stations_per_island(session: Session) -> dict[Island, int]:
    """Total station count per island - used to size each island's N (ceil(50%))."""
    rows = session.execute(select(Station.island, func.count()).group_by(Station.island)).all()
    return dict(rows)


def required_stations(island: Island, stations_per_island_count: dict[Island, int]) -> int:
    """N for one island: at least half its stations, rounded up, never below 1."""
    return max(1, math.ceil(stations_per_island_count[island] * 0.5))


def qualifying_days(
    means: list[tuple[Island, str, date, float, int]],
    stations_per_island_count: dict[Island, int],
) -> set[tuple[Island, date]]:
    """(island, day) pairs where enough of that island's stations exceeded PM10_THRESHOLD."""
    stations_over_threshold: dict[tuple[Island, date], set[str]] = defaultdict(set)
    for island, station_code, day, mean, _valid_hours in means:
        if mean > PM10_THRESHOLD:
            stations_over_threshold[(island, day)].add(station_code)

    return {
        key
        for key, stations in stations_over_threshold.items()
        if len(stations) >= required_stations(key[0], stations_per_island_count)
    }


def _haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance between two (latitude, longitude) points, in kilometres."""
    earth_radius_km = 6371
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    haversine = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * earth_radius_km * math.asin(math.sqrt(haversine))


def neighbouring_islands() -> dict[Island, set[Island]]:
    """Islands within ISLAND_ADJACENCY_KM of each other - a hop the same dust mass could
    plausibly make between two consecutive days."""
    neighbours: dict[Island, set[Island]] = {island: set() for island in ISLAND_CENTROIDS}
    for a, b in combinations(ISLAND_CENTROIDS, 2):
        if _haversine_km(ISLAND_CENTROIDS[a], ISLAND_CENTROIDS[b]) <= ISLAND_ADJACENCY_KM:
            neighbours[a].add(b)
            neighbours[b].add(a)
    return neighbours


class _UnionFind:
    """Standard disjoint-set structure: groups items by repeatedly merging connected pairs."""

    def __init__(self, items: set[tuple[Island, date]]) -> None:
        self._parent = {item: item for item in items}

    def find(self, item: tuple[Island, date]) -> tuple[Island, date]:
        while self._parent[item] != item:
            item = self._parent[item]
        return item

    def union(self, a: tuple[Island, date], b: tuple[Island, date]) -> None:
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            self._parent[root_a] = root_b


def merge_into_episodes(qualifying: set[tuple[Island, date]]) -> list[dict[Island, tuple[date, date]]]:
    """Groups qualifying (island, day) pairs into episodes.

    Two pairs belong to the same episode when they are connected through a chain of
    same-island-consecutive-day or neighbouring-island-adjacent-day steps. Returns one
    dict per episode, mapping each island it touched to that island's own (start, end).
    """
    if not qualifying:
        return []

    neighbours = neighbouring_islands()
    union_find = _UnionFind(qualifying)

    for island, day in qualifying:
        next_day = day + timedelta(days=1)
        linked_islands = neighbours[island] | {island}
        candidates = {(i, day) for i in linked_islands} | {(i, next_day) for i in linked_islands}
        for candidate in candidates & qualifying:
            union_find.union((island, day), candidate)

    groups: dict[tuple[Island, date], list[tuple[Island, date]]] = defaultdict(list)
    for node in qualifying:
        groups[union_find.find(node)].append(node)

    episodes = []
    for group in groups.values():
        islands = {island for island, _ in group}
        episodes.append(
            {
                island: (
                    min(day for i, day in group if i == island),
                    max(day for i, day in group if i == island),
                )
                for island in islands
            }
        )
    return episodes


def _peak(
    island_ranges: dict[Island, tuple[date, date]],
    means: list[tuple[Island, str, date, float, int]],
) -> tuple[float, str]:
    """The highest daily mean (and the station that measured it) across this episode."""
    candidates = [
        (mean, station_code)
        for island, station_code, day, mean, _valid_hours in means
        if island in island_ranges and island_ranges[island][0] <= day <= island_ranges[island][1]
    ]
    return max(candidates)


def _island_peaks(
    island_ranges: dict[Island, tuple[date, date]],
    means: list[tuple[Island, str, date, float, int]],
) -> dict[Island, float]:
    """The highest daily mean on each island, within that island's own dates in the episode.

    Same days and same means as _peak, split by island, so the episode's peak is always
    the highest of its islands' peaks.
    """
    peaks: dict[Island, float] = {}
    for island, _station_code, day, mean, _valid_hours in means:
        if island in island_ranges and island_ranges[island][0] <= day <= island_ranges[island][1]:
            peaks[island] = max(peaks.get(island, mean), mean)
    return peaks


def _data_status(
    island_ranges: dict[Island, tuple[date, date]],
    unverified: set[tuple[Island, date]],
) -> DataStatus:
    """Provisional if any of the episode's island-days has unverified readings, else confirmed.

    Re-running detection once the verified data is loaded turns it into confirmed.
    """
    for island, (start, end) in island_ranges.items():
        day = start
        while day <= end:
            if (island, day) in unverified:
                return DataStatus.PROVISIONAL
            day += timedelta(days=1)
    return DataStatus.CONFIRMED


def save_episodes(
    session: Session,
    episodes: list[dict],
    definition_version: str = DEFINITION_VERSION,
) -> int:
    """Replaces every episode for this definition_version with a freshly detected set.

    Episodes have no natural external key - we generate them, we don't receive them from
    a source - so re-running detection can't upsert by one, the way stations/measurements
    do. Instead, every existing row for this definition_version is deleted and replaced
    wholesale: the same input data and version always produce the same set of episodes,
    so this is still idempotent in effect, just "replace" instead of "upsert".
    """
    existing_ids = session.execute(
        select(Episode.id).where(Episode.definition_version == definition_version)
    ).scalars().all()
    if existing_ids:
        session.execute(delete(EpisodeIsland).where(EpisodeIsland.episode_id.in_(existing_ids)))
        session.execute(delete(Episode).where(Episode.id.in_(existing_ids)))

    for episode in episodes:
        row = Episode(
            start_date=episode["start_date"],
            end_date=episode["end_date"],
            peak_value=episode["peak_value"],
            peak_station_code=episode["peak_station_code"],
            definition_version=definition_version,
            data_status=episode["data_status"],
        )
        session.add(row)
        session.flush()  # populates row.id, needed for the episode_islands rows below
        island_peaks = episode.get("island_peaks", {})
        for island, (start, end) in episode["islands"].items():
            session.add(
                EpisodeIsland(
                    episode_id=row.id,
                    island=island,
                    start_date=start,
                    end_date=end,
                    peak_value=island_peaks.get(island),
                )
            )

    session.commit()
    return len(episodes)


def detect_episodes(session: Session) -> list[dict]:
    """Full pipeline: daily means -> qualifying days -> merged episodes, each with its peak."""
    means = daily_means(session)
    counts = stations_per_island(session)
    qualifying = qualifying_days(means, counts)
    episodes = merge_into_episodes(qualifying)
    unverified = unverified_island_days(session)

    return [
        {
            "start_date": min(start for start, _ in island_ranges.values()),
            "end_date": max(end for _, end in island_ranges.values()),
            "peak_value": _peak(island_ranges, means)[0],
            "peak_station_code": _peak(island_ranges, means)[1],
            "islands": island_ranges,
            "island_peaks": _island_peaks(island_ranges, means),
            "data_status": _data_status(island_ranges, unverified),
        }
        for island_ranges in episodes
    ]
