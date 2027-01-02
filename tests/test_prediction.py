"""Prediction models must be fair to new people and reload exactly."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from conftest import Invented
from ear_rule import prediction as p
from ear_rule.ordinal import Design, FitError, Floats
from test_ear_weight import answers, group


@pytest.fixture(scope="module")
def pilot() -> tuple[dict[str, Floats], Floats, Design]:
    g = group(6, people=3000)
    return p.models(g.table), answers(g, 1 / 6, 7), g.design


def everyone(level: Floats) -> np.ndarray:
    return np.ones(len(level), dtype=bool)


def test_reloaded_models_give_the_same_predictions(
    pilot: tuple[dict[str, Floats], Floats, Design], tmp_path: Path
) -> None:
    columns, level, design = pilot
    trained = p.train(columns, level, design, everyone(level))
    path = tmp_path / "models.json"
    path.write_text(p.models_as_text(trained), encoding="utf-8")
    again = p.read_models(path, columns)
    for name, terms in columns.items():
        np.testing.assert_array_equal(
            p.chance_above(terms, *again[name]),
            p.chance_above(terms, *trained[name]),
        )


@pytest.mark.parametrize("damage", ["slope", "order", "name", "gap"])
def test_a_damaged_model_file_is_refused(
    pilot: tuple[dict[str, Floats], Floats, Design],
    tmp_path: Path,
    damage: str,
) -> None:
    columns, level, design = pilot
    stored = json.loads(
        p.models_as_text(p.train(columns, level, design, everyone(level)))
    )
    model = stored[p.CHALLENGER]
    if damage == "slope":
        model["slopes"].pop()
    elif damage == "order":
        model["cutoffs"].reverse()
    elif damage == "gap":
        model["cutoffs"][0] = None
    else:
        stored["another model"] = stored.pop(p.CHALLENGER)
    path = tmp_path / "models.json"
    path.write_text(json.dumps(stored), encoding="utf-8")
    with pytest.raises((ValueError, TypeError)):
        p.read_models(path, columns)


def test_nobody_is_predicted_by_a_model_that_saw_their_unit(
    pilot: tuple[dict[str, Floats], Floats, Design],
) -> None:
    """Changing the answers of a fold leaves its predictions alone."""
    columns, level, design = pilot
    some = {p.REFERENCE: columns[p.REFERENCE]}
    folds = p.folds_of(design, np.random.default_rng(1))
    held = folds[design.unit] == 0
    changed = np.where(held, 4 - level, level)
    known = everyone(level)
    before = p.held_out_chances(some, level, design, known, folds)
    after = p.held_out_chances(some, changed, design, known, folds)
    for name in before:
        np.testing.assert_array_equal(before[name][held], after[name][held])
        assert (before[name][~held] != after[name][~held]).any()


def test_refitting_cancels_a_wrong_overall_level(
    pilot: tuple[dict[str, Floats], Floats, Design],
) -> None:
    columns, level, design = pilot
    terms = columns[p.CHALLENGER]
    model = p.train({p.CHALLENGER: terms}, level, design, everyone(level))[
        p.CHALLENGER
    ]
    off = p.Model(model.beta, model.cutoffs + 0.8)
    fold = p.folds_of(design, np.random.default_rng(3))[design.unit]
    right = p.recalibrated(terms, model, level, design, fold)
    wrong = p.recalibrated(terms, off, level, design, fold)
    np.testing.assert_allclose(wrong, right, atol=1e-7)
    assert p.losses(terms, *off, level).mean() > right.mean()
    # Answers in a fold leave the cutoffs used for that fold alone.
    changed = np.where(fold == 0, 4 - level, level)
    again = p.recalibrated(terms, model, changed, design, fold)
    same = (fold == 0) & (changed == level)
    np.testing.assert_allclose(again[same], right[same])


def test_shuffled_answers_teach_nothing_unless_they_leak(
    pilot: tuple[dict[str, Floats], Floats, Design],
) -> None:
    """A column that gives the answer away shows what a leak does."""
    columns, level, design = pilot
    rng = np.random.default_rng(8)
    shuffled = rng.permutation(level)
    honest = columns[p.CHALLENGER]
    leaky = np.column_stack([honest, shuffled + rng.normal(size=len(level))])
    chances = p.held_out_chances(
        {"honest": honest, "leaky": leaky},
        shuffled,
        design,
        everyone(level),
        p.folds_of(design, rng),
    )
    error = {m: p.error_of(c, shuffled).mean() for m, c in chances.items()}
    assert error["honest"] > 0.999 * error[p.NOTHING]
    assert error["leaky"] < 0.9 * error[p.NOTHING]


def test_people_over_69_are_predicted_as_if_69() -> None:
    table = pd.DataFrame(
        {"age": [69.0, 80.0], "male": 1.0, "better": 30.0, "worse": 40.0}
    )
    for name, terms in p.models(table).items():
        np.testing.assert_array_equal(terms[0], terms[1], err_msg=name)


def test_hearing_alone_leaves_out_sex_and_age() -> None:
    table = pd.DataFrame(
        {"age": [25.0, 60.0], "male": [0.0, 1.0], "better": 30.0, "worse": 40}
    )
    both, alone = p.models(table), p.models(table, background=False)
    assert set(both) - set(alone) == {p.NO_HEARING}
    for name, terms in alone.items():
        np.testing.assert_array_equal(terms[0], terms[1], err_msg=name)
        np.testing.assert_array_equal(terms, both[name][:, 3:])


def test_the_model_without_predictors_uses_the_survey_weights() -> None:
    unit = np.repeat(np.arange(10), 40)
    level = np.tile(np.arange(5.0), 80)
    design = Design(np.where(level == 0, 6.0, 1.0), unit // 2, unit)
    folds = p.folds_of(design, np.random.default_rng(0))
    found = p.held_out_chances({}, level, design, everyone(level), folds)
    assert found[p.NOTHING] == pytest.approx(
        np.tile([0.4, 0.3, 0.2, 0.1], (400, 1))
    )


def test_refitting_counts_a_weight_of_two_as_two_people() -> None:
    rng = np.random.default_rng(6)
    link, level = rng.normal(size=600), rng.integers(0, 5, 600) * 1.0
    weight = np.where(level > 2, 2.0, 1.0)
    twice = np.repeat(np.arange(600), weight.astype(int))
    start = np.arange(4.0)
    weighted = p.refit_cutoffs(link, level, weight, start)
    copied = p.refit_cutoffs(
        link[twice], level[twice], np.ones(len(twice)), start
    )
    np.testing.assert_allclose(weighted, copied, atol=1e-6)
    plain = p.refit_cutoffs(link, level, np.ones(600), start)
    assert np.abs(weighted - plain).max() > 0.1


def test_an_answer_that_nobody_gave_stops_the_refitting() -> None:
    rng = np.random.default_rng(6)
    link, level = rng.normal(size=300), rng.integers(0, 4, 300) * 1.0
    with pytest.raises(FitError, match="nobody gave"):
        p.refit_cutoffs(link, level, np.ones(300), np.arange(4.0))


def test_gains_match_a_calculation_by_hand() -> None:
    """One person per unit, two units in each of two strata."""
    design = Design(np.ones(4), np.array([0, 0, 1, 1]), np.arange(4))
    loss = {
        p.NO_HEARING: np.array([10.0, 12.0, 11.0, 15.0]),
        p.REFERENCE: np.array([6.0, 6.0, 7.0, 7.0]),
        p.CHALLENGER: np.array([4.0, 5.0, 4.0, 3.0]),
    }
    zero = np.array([True, True, False, False])
    found = p.gains_of(loss, zero, design)
    # Gains of 2, 1, 3 and 4, with a mean of 2.5.
    assert found["gain"][p.CHALLENGER] == pytest.approx(2.5)
    assert found["gain"]["zero scores"] == pytest.approx(0.75)
    variance = ((2 - 1) ** 2 + (3 - 4) ** 2) / 4**2
    assert found["t"][p.CHALLENGER] == pytest.approx(2.5 / variance**0.5)
    # The score improves by 5.5 on average, and the challenger by 8.
    share, low, high = found["kept"]
    assert share == pytest.approx(5.5 / 8)
    limit = p.limit_of(design)
    for ratio in (low, high):
        # Fieller: at each end, the difference is exactly at the limit.
        each = (loss[p.NO_HEARING] - loss[p.REFERENCE]) - ratio * (
            loss[p.NO_HEARING] - loss[p.CHALLENGER]
        )
        mean, covariance = p.survey_mean(design, each[:, None])
        assert abs(mean[0]) == pytest.approx(limit * covariance[0, 0] ** 0.5)


def test_calibration_groups_hold_equal_weight_and_ignore_row_order() -> None:
    rng = np.random.default_rng(4)
    chance = np.round(rng.random(3000), 2)
    weight = 0.2 + 5 * chance
    include = rng.random(3000) < 0.8
    group = p.equal_groups(chance, weight, include)
    held = np.bincount(group[include], weights=weight[include])
    assert held / held.sum() == pytest.approx([0.2] * 5, abs=0.015)
    assert (group[~include] == -1).all()
    order = rng.permutation(3000)
    again = p.equal_groups(chance[order], weight[order], include[order])
    np.testing.assert_array_equal(again, group[order])


def test_a_simple_sample_gets_the_exact_interval() -> None:
    """Every person is a unit, so the survey adds nothing."""
    flag = np.zeros(4000, dtype=bool)
    flag[:60] = True
    design = Design(np.ones(4000), np.zeros(4000, dtype=int), np.arange(4000))
    found = p.survey_share(design, flag, np.ones(4000, dtype=bool))
    exact = stats.binomtest(60, 4000).proportion_ci(method="exact")
    assert (found["low"], found["high"]) == pytest.approx(exact, rel=0.01)
    assert found["reliable"]


def test_a_share_of_zero_keeps_an_upper_limit() -> None:
    unit = np.repeat(np.arange(20), 10)
    design = Design(np.ones(200), unit // 2, unit)
    nobody = np.zeros(200, dtype=bool)
    found = p.survey_share(design, nobody, ~nobody)
    assert found["low"] == 0
    assert 0.01 < found["high"] < 0.05
    few = p.survey_share(design, unit == 0, np.arange(200) < 20)
    assert not few["reliable"]


def test_clustering_widens_the_interval() -> None:
    rng = np.random.default_rng(9)
    unit = np.repeat(np.arange(30), 50)
    alike = rng.random(30)[unit] < 0.4
    design = Design(np.ones(1500), unit // 2, unit)
    found = p.survey_share(design, alike, np.ones(1500, dtype=bool))
    simple = stats.binomtest(int(alike.sum()), 1500).proportion_ci()
    assert found["high"] - found["low"] > 3 * (simple.high - simple.low)


def test_the_log_score_is_best_for_the_true_chances() -> None:
    chance = np.array([[0.5, 0.3, 0.2, 0.1]])
    assert p.log_scores(chance, np.array([0.0])) == pytest.approx(np.log(2))
    assert p.log_scores(chance, np.array([4.0])) == pytest.approx(np.log(10))
    truth = np.array([0.5, 0.2, 0.1, 0.1, 0.1])

    def expected(above: list[float]) -> float:
        rows = np.tile(above, (5, 1))
        return float(truth @ p.log_scores(rows, np.arange(5.0)))

    assert expected([0.5, 0.3, 0.2, 0.1]) < expected([0.4, 0.3, 0.2, 0.1])
    assert expected([0.5, 0.3, 0.2, 0.1]) < expected([0.5, 0.3, 0.2, 0.05])


def test_the_two_parts_of_a_gain_add_up(
    pilot: tuple[dict[str, Floats], Floats, Design],
) -> None:
    columns, level, design = pilot
    trained = p.train(columns, level, design, everyone(level))
    loss = {m: p.losses(columns[m], *t, level) for m, t in trained.items()}
    zero = level < 2
    inside = p.gains_of(loss, zero, design)["gain"]
    outside = p.gains_of(loss, ~zero, design)["gain"]
    assert inside["zero scores"] + outside["zero scores"] == pytest.approx(
        inside[p.CHALLENGER]
    )


def test_calibration_follows_the_true_chances() -> None:
    rng = np.random.default_rng(2)
    people = 20_000
    link = rng.normal(size=people)
    cutoffs = np.array([0.5, 1.5, 2.5, 3.5])
    chance = p.chance_above(link[:, None], np.ones(1), cutoffs)
    level = (rng.random(people)[:, None] < chance).sum(axis=1).astype(float)
    unit = rng.integers(0, 40, people)
    design = Design(rng.uniform(0.5, 2, people), unit // 2, unit)
    include = rng.random(people) < 0.9
    found = p.calibration(chance, level, design, include)
    assert [len(rows) for rows in found] == [5] * 4
    for rows in found:
        assert sum(r["people"] for r in rows) == include.sum()
        predicted = [r["predicted"] for r in rows]
        assert predicted == sorted(predicted)
        for r in rows:
            assert r["share"] == pytest.approx(r["predicted"], abs=0.03)
            assert r["low"] <= r["share"] <= r["high"]


@pytest.mark.parametrize(
    "chance",
    [
        [[0.9, 0.5, 0.2, np.nan]],
        [[1.1, 0.5, 0.2, 0.1]],
        [[0.2, 0.5, 0.1, 0.0]],
        [[0.9, 0.5, 0.2]],
    ],
)
def test_an_impossible_prediction_stops_the_scoring(
    chance: list[list[float]],
) -> None:
    with pytest.raises(ValueError, match="chance"):
        p.error_of(np.array(chance), np.array([1.0]))


@pytest.mark.skipif(
    shutil.which("Rscript") is None, reason="R is installed in CI only"
)
def test_survey_averages_match_the_r_survey_package(
    invented: Invented, tmp_path: Path
) -> None:
    design, value = invented.design, invented.x[:, 0] ** 2
    keep = invented.x[:, 1] < 2
    pd.DataFrame(
        {
            "v": value,
            "w": design.weight,
            "s": design.stratum,
            "u": design.unit,
            "g": keep,
        }
    ).to_csv(tmp_path / "data.csv", index=False)
    script = Path(__file__).parent / "survey_mean_check.R"
    subprocess.run(["Rscript", str(script), str(tmp_path)], check=True)
    theirs = pd.read_csv(tmp_path / "result.csv")
    mean, covariance = p.survey_mean(design, value[:, None], keep)
    assert mean[0] == pytest.approx(theirs["mean"][0], rel=1e-9)
    assert covariance[0, 0] ** 0.5 == pytest.approx(theirs["se"][0], rel=1e-9)
