import pytest

from src.stats import games_needed, holm, p_value_vs_half, wilson


def test_wilson_contains_estimate_and_narrows():
    lo, hi = wilson(55, 100)
    assert lo < 0.55 < hi
    assert hi - lo > wilson(5500, 10000)[1] - wilson(5500, 10000)[0]
    assert wilson(0, 10)[0] == 0.0 and wilson(10, 10)[1] == pytest.approx(1.0)


def test_p_value():
    assert p_value_vs_half(50, 100) == pytest.approx(1.0)
    assert p_value_vs_half(600, 1000) < 1e-8


def test_holm_step_down():
    assert holm([0.01, 0.04, 0.03]) == [True, False, False]
    assert holm([0.001, 0.01, 0.02]) == [True, True, True]


def test_sample_size_for_five_points():
    assert games_needed(0.55) == 783
