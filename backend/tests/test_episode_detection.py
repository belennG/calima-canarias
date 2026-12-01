from datetime import date

from calima_api.episodes.detection import (
    _peak,
    merge_into_episodes,
    neighbouring_islands,
    qualifying_days,
    required_stations,
)
from calima_api.models import Island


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
