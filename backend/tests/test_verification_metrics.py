import math
from datetime import date

import pytest

from calima_api.verification.metrics import (
    bias,
    cells_to_stations,
    false_alarm_ratio,
    group_rows_by_cell,
    mean_absolute_error,
    probability_of_detection,
    round_to_cams_grid,
)

DAY = date(2020, 2, 22)


def test_bias_is_positive_when_forecast_overpredicts():
    rows = [("A", DAY, 60.0, 50.0), ("A", date(2020, 2, 23), 70.0, 50.0)]

    assert bias(rows) == 15.0


def test_bias_is_negative_when_forecast_underpredicts():
    rows = [("A", DAY, 40.0, 50.0)]

    assert bias(rows) == -10.0


def test_mean_absolute_error_ignores_direction():
    # one over-prediction, one under-prediction of the same size - bias would cancel
    # these out to 0, MAE should not
    rows = [("A", DAY, 60.0, 50.0), ("A", date(2020, 2, 23), 40.0, 50.0)]

    assert bias(rows) == 0.0
    assert mean_absolute_error(rows) == 10.0


def test_probability_of_detection_counts_hits_over_real_events():
    rows = [
        ("A", DAY, 60.0, 60.0),  # real event, correctly predicted: hit
        ("B", DAY, 10.0, 70.0),  # real event, missed
        ("C", DAY, 60.0, 10.0),  # false alarm, not a real event - doesn't count for POD
    ]

    assert probability_of_detection(rows) == 0.5  # 1 hit of 2 real events


def test_false_alarm_ratio_counts_false_alarms_over_predicted_events():
    rows = [
        ("A", DAY, 60.0, 60.0),  # hit
        ("B", DAY, 60.0, 10.0),  # false alarm
        ("C", DAY, 60.0, 10.0),  # false alarm
    ]

    assert false_alarm_ratio(rows) == pytest.approx(2 / 3)


def test_probability_of_detection_is_nan_when_no_real_events():
    rows = [("A", DAY, 10.0, 10.0)]

    assert math.isnan(probability_of_detection(rows))


def test_round_to_cams_grid_matches_exactly_for_two_stations_in_the_same_cell():
    # -15.59 and -15.61 (two real-looking station longitudes) both round to the same
    # grid line - without the fix, float division/multiplication left them as
    # -15.600000000000001 and -15.6, which never compared equal.
    assert round_to_cams_grid(-15.59) == round_to_cams_grid(-15.61) == -15.6


def test_cells_to_stations_groups_stations_sharing_a_cell():
    cells = {"A": (28.0, -16.0), "B": (28.0, -16.0), "C": (27.6, -17.2)}

    grouped = cells_to_stations(cells)

    assert sorted(grouped[(28.0, -16.0)]) == ["A", "B"]
    assert grouped[(27.6, -17.2)] == ["C"]


def test_group_rows_by_cell_averages_observed_across_stations_in_the_same_cell():
    cells = {"A": (28.0, -16.0), "B": (28.0, -16.0)}
    # A and B share a cell and were given the same CAMS forecast, but measured
    # different values that day - the cell's observed value should be their mean.
    rows = [("A", DAY, 60.0, 50.0), ("B", DAY, 60.0, 70.0)]

    [cell_row] = group_rows_by_cell(rows, cells)

    assert cell_row == ((28.0, -16.0), DAY, 60.0, 60.0)


def test_group_rows_by_cell_keeps_different_cells_and_days_separate():
    cells = {"A": (28.0, -16.0), "C": (27.6, -17.2)}
    rows = [
        ("A", DAY, 60.0, 50.0),
        ("A", date(2020, 2, 23), 40.0, 30.0),  # same station, different day
        ("C", DAY, 10.0, 5.0),  # different station, different cell
    ]

    cell_rows = group_rows_by_cell(rows, cells)

    assert sorted(cell_rows) == [
        ((27.6, -17.2), DAY, 10.0, 5.0),
        ((28.0, -16.0), DAY, 60.0, 50.0),
        ((28.0, -16.0), date(2020, 2, 23), 40.0, 30.0),
    ]
