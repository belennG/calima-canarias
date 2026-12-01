import math
from datetime import date

import pytest

from calima_api.verification.metrics import (
    bias,
    false_alarm_ratio,
    mean_absolute_error,
    probability_of_detection,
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
