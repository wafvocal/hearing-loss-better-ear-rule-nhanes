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


def left_out_by(reason: str) -> pd.DataFrame:
    """A group where one answer decides who misses the hearing test."""
    rng = np.random.default_rng(3)
    people = 12_000
    table = pd.DataFrame(
        {name: rng.integers(0, 2, people) * 1.0 for name in CONFOUNDERS}
    )
    table["male"] = rng.integers(0, 2, people).astype(float)
    table["age"] = rng.uniform(20, 69, people)
    table["rating"] = rng.integers(1, 7, people).astype(float)
    unknown = rng.random(people) < 0.3
    table.loc[unknown, "firearms"] = np.nan
    table["eligible"] = rng.random(people) < 0.5
    marked = unknown if reason == "unknown" else table["rating"].ge(4)
    marked = marked if reason == "unknown" else marked.to_numpy(bool)
    table["marked"] = marked.astype(float)
    stays = rng.random(people) > np.where(marked, 0.6, 0.05)
    table["complete"] = table["eligible"] & stays
    return table


@pytest.mark.parametrize("reason", ["rating", "unknown"])
def test_each_reason_for_a_missing_test_is_used(reason: str) -> None:
    table = left_out_by(reason)
    unit = np.arange(len(table)) % 30
    design = Design(np.ones(len(table)), unit // 2, unit)
    weight, chance = b.completeness_weights(table, design)
    due, done = table["eligible"], table["complete"]
    target = table["marked"][due].mean()
    after = np.average(table["marked"][done], weights=weight[done])
    assert after == pytest.approx(target, abs=0.01)
    # Only people who were due a test shape the chances.
    assert chance[due].mean() == pytest.approx(done[due].mean(), abs=0.01)


def test_groups_that_never_vary_but_differ_are_refused() -> None:
    first = pd.DataFrame({"weight": [1.0, 1.0], "x": [0.0, 0.0]})
    with pytest.raises(ValueError, match="x differs"):
        b.differences(first, first.assign(x=1.0), ["x"])
    assert b.differences(first, first, ["x"]) == {"x": 0.0}
