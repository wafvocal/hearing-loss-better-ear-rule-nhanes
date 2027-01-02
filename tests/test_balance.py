"""Weights for people left out must restore the full group."""

import numpy as np
import pandas as pd
import pytest

from ear_rule import balance as b
from ear_rule.ordinal import Design
from ear_rule.surveys import CONFOUNDERS


def test_equal_weights_keep_every_person() -> None:
    assert b.effective_people(np.full(50, 3.0)) == pytest.approx(50)
    assert b.effective_people(np.array([1.0, 1.0, 1e9])) == pytest.approx(1)


def test_a_gap_is_measured_in_standard_deviations() -> None:
    first = pd.DataFrame({"weight": [1.0, 1.0], "x": [0.0, 2.0]})
    second = pd.DataFrame({"weight": [3.0, 1.0, 5.0], "x": [2, 6, np.nan]})
    # Means 1 and 3, variances 1 and 3.
    assert b.differences(first, second, ["x"])["x"] == pytest.approx(2**0.5)


def test_weights_restore_what_the_people_left_out_had() -> None:
    rng = np.random.default_rng(1)
    people = 12_000
    table = pd.DataFrame(
        {name: rng.integers(0, 2, people) * 1.0 for name in CONFOUNDERS}
    )
    table["spanish_interview"] = (rng.random(people) < 0.2).astype(float)
    table["male"] = rng.integers(0, 2, people).astype(float)
    table["age"] = rng.uniform(20, 69, people)
    table["rating"] = rng.integers(1, 7, people).astype(float)
    table.loc[:200, "firearms"] = np.nan
    table["eligible"] = rng.random(people) < 0.9
    left = np.where(table["spanish_interview"] == 1, 0.5, 0.1)
    table["complete"] = table["eligible"] & (rng.random(people) > left)
    unit = rng.integers(0, 30, people)
    design = Design(rng.uniform(0.5, 2, people), unit // 2, unit)
    weight, chance = b.completeness_weights(table, design)
    due, done = table["eligible"], table["complete"]
    share = table["spanish_interview"]
    target = np.average(share[due], weights=design.weight[due])
    before = np.average(share[done], weights=design.weight[done])
    after = np.average(share[done], weights=weight[done])
    assert before < target - 0.05
    assert after == pytest.approx(target, abs=0.003)
    assert np.isfinite(chance[due]).all()
    assert np.isnan(chance[~due]).all()
