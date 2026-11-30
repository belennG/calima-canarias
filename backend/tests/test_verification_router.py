import math

from calima_api.routers.verification import nan_to_none


def test_nan_to_none_turns_nan_into_none():
    assert nan_to_none(float("nan")) is None


def test_nan_to_none_leaves_a_real_number_untouched():
    assert nan_to_none(0.5) == 0.5
    assert nan_to_none(0.0) == 0.0


def test_nan_to_none_is_the_identity_for_non_nan_edge_values():
    assert math.isinf(nan_to_none(float("inf")))
