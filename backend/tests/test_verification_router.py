import math

from calima_api.verification.store import json_safe, nan_to_none


def test_nan_to_none_turns_nan_into_none():
    assert nan_to_none(float("nan")) is None


def test_nan_to_none_leaves_a_real_number_untouched():
    assert nan_to_none(0.5) == 0.5
    assert nan_to_none(0.0) == 0.0


def test_nan_to_none_is_the_identity_for_non_nan_edge_values():
    assert math.isinf(nan_to_none(float("inf")))


def test_json_safe_turns_nan_pod_and_far_into_none_and_keeps_the_rest():
    rows = [{"lead_time_hours": 24, "year": 2020, "bias": 3.5, "pod": math.nan, "far": 0.25}]

    assert json_safe(rows) == [{"lead_time_hours": 24, "year": 2020, "bias": 3.5, "pod": None, "far": 0.25}]

