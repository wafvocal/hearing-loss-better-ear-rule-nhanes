"""Chances that a pick is right, from counts worked out by hand."""

import numpy as np
import pytest

import check_formula_recovery as r
from ear_rule.ordinal import Floats


def even() -> dict[str, Floats]:
    """Every setting picks each of the four formulas equally often."""
    return {name: np.full(4, 0.25) for name in r.WORLDS}


def test_picks_without_information_are_right_by_chance() -> None:
    found = r.chances(even())
    assert found["one of the four is true"] == pytest.approx([0.25] * 4)
    assert found["all eight settings"] == pytest.approx([0.125] * 4)
    # Six of the eight settings weigh the ears at 5:1.
    assert found["right ear weight"] == pytest.approx(
        [0.75, 0.75, 0.25, 0.25]
    )


def test_perfect_picks_are_always_right_when_one_formula_is_true() -> None:
    picked = {
        name: np.eye(4)[i] if i < 4 else np.zeros(4)
        for i, name in enumerate(r.WORLDS)
    }
    found = r.chances(picked)
    assert found["one of the four is true"] == pytest.approx([1.0] * 4)


def test_failed_runs_stay_in_the_count() -> None:
    run = {
        "later survey": 0,
        "refitted": 0,
        "cross-validation": 1,
        "truly best": 0,
        "regret": 0.0,
        "refitted regret": 0.0,
        "cross-validation regret": 2.0,
        "close": True,
    }
    worse = {**run, "later survey": 1, "regret": 3.0}
    found = r.summary([run, run, worse, {**worse, "regret": 1.0}, None])
    assert (found["finished"], found["failed"]) == (4, 1)
    assert found["picked_on_later_survey"][r.NAMES[0]] == pytest.approx(0.4)
    assert found["regret"]["mean"] == pytest.approx(1.0)
    assert found["regret_of_those"]["mean"] == pytest.approx(2.0)
    low, high = found["picked_on_later_survey_interval"][r.NAMES[0]]
    assert low < 0.4 < high
