from datetime import date

from calima_api.episodes.detection import (
    _data_status,
    _island_peaks,
    _peak,
    match_existing_episodes,
    merge_into_episodes,
    neighbouring_islands,
    qualifying_days,
    required_stations,
)
from calima_api.models import DataStatus, Island


def test_required_stations_is_half_rounded_up_never_below_one():
    counts = {
        Island.EL_HIERRO: 1,
        Island.LA_GOMERA: 2,
        Island.LANZAROTE: 4,
        Island.FUERTEVENTURA: 5,
        Island.GRAN_CANARIA: 17,
        Island.TENERIFE: 22,
    }

    assert required_stations(Island.EL_HIERRO, counts) == 1
    assert required_stations(Island.LA_GOMERA, counts) == 1
    assert required_stations(Island.LANZAROTE, counts) == 2
    assert required_stations(Island.FUERTEVENTURA, counts) == 3
    assert required_stations(Island.GRAN_CANARIA, counts) == 9
    assert required_stations(Island.TENERIFE, counts) == 11


def test_qualifying_days_needs_n_stations_over_threshold_same_island_same_day():
    counts = {Island.LANZAROTE: 4}  # N = 2
    day = date(2020, 2, 22)
    means = [
        (Island.LANZAROTE, "A", day, 60.0, 24),
        (Island.LANZAROTE, "B", day, 55.0, 24),
        (Island.LANZAROTE, "C", day, 10.0, 24),  # below threshold, doesn't count
    ]

    assert qualifying_days(means, counts) == {(Island.LANZAROTE, day)}


def test_qualifying_days_excludes_days_below_the_island_n():
    counts = {Island.LANZAROTE: 4}  # N = 2
    day = date(2020, 2, 22)
    means = [(Island.LANZAROTE, "A", day, 60.0, 24)]  # only 1 station over, N needs 2

    assert qualifying_days(means, counts) == set()


def test_neighbouring_islands_matches_real_geography():
    neighbours = neighbouring_islands()

    # Tenerife and La Gomera are ~62 km apart - well under the 180 km cutoff.
    assert Island.LA_GOMERA in neighbours[Island.TENERIFE]
    # Gran Canaria and Lanzarote are ~226 km apart - over the cutoff.
    assert Island.LANZAROTE not in neighbours[Island.GRAN_CANARIA]


def test_merge_into_episodes_joins_consecutive_days_same_island():
    qualifying = {
        (Island.TENERIFE, date(2020, 2, 22)),
        (Island.TENERIFE, date(2020, 2, 23)),
        (Island.TENERIFE, date(2020, 2, 24)),
    }

    [episode] = merge_into_episodes(qualifying)

    assert episode == {Island.TENERIFE: (date(2020, 2, 22), date(2020, 2, 24))}


def test_merge_into_episodes_keeps_non_consecutive_days_separate():
    qualifying = {
        (Island.TENERIFE, date(2020, 2, 22)),
        (Island.TENERIFE, date(2020, 2, 28)),  # 6 days later, not connected
    }

    episodes = merge_into_episodes(qualifying)

    assert len(episodes) == 2


def test_merge_into_episodes_joins_neighbouring_islands_on_adjacent_days():
    qualifying = {
        (Island.LANZAROTE, date(2020, 2, 22)),
        (Island.FUERTEVENTURA, date(2020, 2, 23)),  # neighbour, next day
    }

    [episode] = merge_into_episodes(qualifying)

    assert episode == {
        Island.LANZAROTE: (date(2020, 2, 22), date(2020, 2, 22)),
        Island.FUERTEVENTURA: (date(2020, 2, 23), date(2020, 2, 23)),
    }


def test_merge_into_episodes_does_not_join_distant_islands():
    qualifying = {
        (Island.LANZAROTE, date(2020, 2, 22)),
        (Island.EL_HIERRO, date(2020, 2, 22)),  # same day, but not neighbours
    }

    episodes = merge_into_episodes(qualifying)

    assert len(episodes) == 2


def test_peak_finds_the_highest_mean_within_the_episode_range():
    island_ranges = {Island.TENERIFE: (date(2020, 2, 22), date(2020, 2, 23))}
    means = [
        (Island.TENERIFE, "A", date(2020, 2, 22), 60.0, 24),
        (Island.TENERIFE, "B", date(2020, 2, 23), 95.0, 24),
        (Island.TENERIFE, "C", date(2020, 2, 24), 999.0, 24),  # outside the range
    ]

    assert _peak(island_ranges, means) == (95.0, "B")


def test_island_peaks_takes_each_islands_highest_mean_within_its_own_dates():
    island_ranges = {
        Island.TENERIFE: (date(2020, 2, 22), date(2020, 2, 23)),
        Island.GRAN_CANARIA: (date(2020, 2, 23), date(2020, 2, 24)),
    }
    means = [
        (Island.TENERIFE, "A", date(2020, 2, 22), 60.0, 24),
        (Island.TENERIFE, "B", date(2020, 2, 23), 95.0, 24),
        (Island.TENERIFE, "B", date(2020, 2, 24), 400.0, 24),  # after Tenerife's dates
        (Island.GRAN_CANARIA, "C", date(2020, 2, 22), 500.0, 24),  # before Gran Canaria's dates
        (Island.GRAN_CANARIA, "C", date(2020, 2, 24), 180.0, 24),
        (Island.LANZAROTE, "D", date(2020, 2, 23), 900.0, 24),  # not in this episode
    ]

    assert _island_peaks(island_ranges, means) == {Island.TENERIFE: 95.0, Island.GRAN_CANARIA: 180.0}


def test_episode_peak_is_the_highest_island_peak():
    island_ranges = {
        Island.TENERIFE: (date(2020, 2, 22), date(2020, 2, 23)),
        Island.LA_GOMERA: (date(2020, 2, 22), date(2020, 2, 22)),
    }
    means = [
        (Island.TENERIFE, "A", date(2020, 2, 23), 140.0, 24),
        (Island.LA_GOMERA, "B", date(2020, 2, 22), 210.0, 24),
    ]

    assert _peak(island_ranges, means)[0] == max(_island_peaks(island_ranges, means).values())


def test_data_status_is_provisional_when_any_island_day_has_unverified_readings():
    island_ranges = {
        Island.TENERIFE: (date(2026, 3, 1), date(2026, 3, 3)),
        Island.GRAN_CANARIA: (date(2026, 3, 2), date(2026, 3, 2)),
    }
    unverified = {(Island.GRAN_CANARIA, date(2026, 3, 2))}

    assert _data_status(island_ranges, unverified) == DataStatus.PROVISIONAL


def test_data_status_ignores_unverified_days_outside_the_islands_own_dates():
    island_ranges = {Island.TENERIFE: (date(2026, 3, 1), date(2026, 3, 3))}
    unverified = {
        # Same island, the day after the episode ends.
        (Island.TENERIFE, date(2026, 3, 4)),
        # Inside the dates, but an island the episode did not reach.
        (Island.LANZAROTE, date(2026, 3, 2)),
    }

    assert _data_status(island_ranges, unverified) == DataStatus.CONFIRMED


def test_match_existing_episodes_keeps_ids_for_same_dates_and_islands_only():
    existing = {
        (date(2020, 2, 22), date(2020, 2, 26), frozenset({Island.TENERIFE, Island.GRAN_CANARIA})): 457,
        (date(2021, 1, 5), date(2021, 1, 6), frozenset({Island.LANZAROTE})): 480,
        (date(2022, 3, 1), date(2022, 3, 2), frozenset({Island.LA_PALMA})): 500,
    }
    same = {
        "start_date": date(2020, 2, 22),
        "end_date": date(2020, 2, 26),
        "islands": {
            Island.GRAN_CANARIA: (date(2020, 2, 22), date(2020, 2, 25)),
            Island.TENERIFE: (date(2020, 2, 23), date(2020, 2, 26)),
        },
    }
    # Same start, one more day: a different episode now.
    longer = {
        "start_date": date(2021, 1, 5),
        "end_date": date(2021, 1, 7),
        "islands": {Island.LANZAROTE: (date(2021, 1, 5), date(2021, 1, 7))},
    }

    kept, new, removed = match_existing_episodes(existing, [same, longer])

    assert kept == {457: same}
    assert new == [longer]
    assert removed == {480, 500}

