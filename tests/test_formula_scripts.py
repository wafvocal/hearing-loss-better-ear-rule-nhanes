"""Chances that a pick is right, from counts worked out by hand."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import check_formula_recovery as r
import compare_formulas as c
from ear_rule.ordinal import Design, Floats
from ear_rule.prediction import Model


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


def test_changes_are_measured_from_the_ama_formula() -> None:
    """Three people, whose scores move by 0, 5 and 8 points."""
    scores = [np.array([0.0, 20.0, 40.0]) for _ in c.GRID]
    scores[0] = np.array([0.0, 25.0, 48.0])
    alone = [s.copy() for s in scores]
    alone[0][2] = 40.0
    weight, everyone = np.array([1.0, 1.0, 2.0]), np.ones(3, dtype=bool)
    found = c.changes(scores, alone, everyone, weight)
    assert found[0]["moved_by_5_points_or_more"] == pytest.approx(0.75)
    assert found[0]["average_change_in_points"] == pytest.approx(21 / 4)
    assert found[0]["score_zero"] == pytest.approx(0.25)
    assert found[0]["ears_with_unequal_scores"] == 1
    assert found[c.RULE]["moved_by_5_points_or_more"] == 0


def test_a_formula_that_predicts_better_has_a_positive_gain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unit = np.repeat(np.arange(20), 10)
    design = Design(np.ones(200), unit // 2, unit)
    errors = np.full((200, len(c.GRID)), 0.5)
    errors[:, 4] = 0.3
    known = np.ones(200, dtype=bool)
    prepared = (design, None, known, None, None, None)
    monkeypatch.setattr(c, "prepared", lambda _: prepared)
    monkeypatch.setattr(
        c, "grouped_errors", lambda *_: (errors, np.full(200, 0.6))
    )
    _, found = c.one_grouping((False, 0))
    assert found["gain"][4] == pytest.approx(0.2)
    assert found["gain"][-1] == pytest.approx(-0.1)
    assert found["winner"] == 4


def test_regret_is_measured_from_the_best_candidate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        r, "excess_errors", lambda *_: np.array([0.7, 0.4, 0.9, 0.6])
    )
    unit = np.repeat(np.arange(10), 30)
    design = Design(np.ones(300), unit // 2, unit)
    level = np.tile(np.arange(5.0), 60)
    table = pd.DataFrame(
        {"age": 50.0, "male": 0.0, "better": 30.0 + unit, "worse": 50.0},
        index=range(300),
    )
    group = SimpleNamespace(design=design, table=table)
    columns = r.models(table)
    known = np.ones(300, dtype=bool)
    monkeypatch.setattr(
        r,
        "stored",
        lambda: (group, level, known, [group], [columns], columns),
    )
    flat = np.zeros((300, 4))
    monkeypatch.setattr(r, "setting", lambda _: (flat, flat, flat))
    model = Model(np.zeros(7), np.array([0.0, 1.0, 2.0, 3.0]))
    monkeypatch.setattr(r, "train", lambda *_: dict.fromkeys(r.NAMES, model))
    monkeypatch.setattr(r, "draw", lambda *_: level)
    found = r.one_run("25 dB, 5:1", np.random.default_rng(0), False)
    assert found is not None
    # All four predict alike, so the first one is picked.
    assert found["later survey"] == found["refitted"] == 0
    assert found["truly best"] == 1
    assert found["regret"] == pytest.approx(0.3)
    assert found["refitted regret"] == pytest.approx(0.3)
