"""The right formula must win when nothing hides it."""

import numpy as np
import pytest

from ear_rule import formulas as f
from ear_rule import prediction as p
from ear_rule.ear_weight import score_curve
from ear_rule.ordinal import Design, Floats
from test_ear_weight import answers, group


def ears(g: object) -> tuple[Floats, Floats]:
    table = g.table  # type: ignore[attr-defined]
    return table["better"].to_numpy(float), table["worse"].to_numpy(float)


def test_the_grid_holds_thirty_formulas_and_the_rule_once() -> None:
    assert len(set(f.GRID)) == 30
    assert f.GRID.count(f.AMA) == 1


def test_scores_follow_the_formula() -> None:
    better, worse = np.array([20.0, 40.0, 95.0]), np.array([26.0, 60.0, 95.0])
    rule = f.two_ear_score(better, worse, f.AMA)
    assert rule == pytest.approx([1.5 / 6, (5 * 22.5 + 52.5) / 6, 100])
    lower = f.two_ear_score(better, worse, f.Formula(15.0, 0.5))
    assert lower[0] == pytest.approx((7.5 + 16.5) / 2)


@pytest.mark.parametrize("start", f.STARTS)
def test_the_second_version_keeps_the_level_of_100_points(
    start: float,
) -> None:
    level = np.array([f.FULL_LEVEL - 0.1, f.FULL_LEVEL])
    kept = f.two_ear_score(level, level, f.Formula(start, 0.25, True))
    assert kept[0] < 100
    assert kept[1] == pytest.approx(100)
    usual = f.two_ear_score(level, level, f.Formula(start, 0.25))
    assert (usual[0] < 100) == (start >= 25)


def test_four_formulas_match_the_models_of_question_two() -> None:
    g = group(2, people=500)
    for start, share in p.FORMULAS.values():
        mine = f.score_bends(
            f.two_ear_score(*ears(g), f.Formula(start, share))
        )
        np.testing.assert_allclose(
            mine, score_curve(*ears(g), share, start), atol=1e-12
        )


@pytest.mark.parametrize("truth", list(p.FORMULAS))
def test_a_truth_without_noise_returns_its_own_formula(truth: str) -> None:
    early, late = group(3, people=2500), group(4, people=2500)
    columns = [
        {m: t for m, t in p.models(g.table).items() if m in p.FORMULAS}
        for g in (early, late)
    ]
    slopes = np.array([0.1, 0.02, 0.0, 0.5, -0.1, -0.1, -0.05])
    model = p.Model(slopes, np.array([1.0, 2.0, 3.0, 4.0]))
    chances = [p.chance_above(c[truth], *model) for c in columns]
    trained = f.train_without_noise(columns[0], chances[0], early.design)
    np.testing.assert_allclose(trained[truth].beta, slopes, atol=1e-4)
    excess = f.excess_errors(columns[1], trained, chances[1], late.design)
    picked = f.first_lowest(excess)
    assert list(p.FORMULAS)[picked] == truth
    assert excess[picked] == pytest.approx(0, abs=1e-9)
    assert np.sort(excess)[1] > 1e-7


def test_a_tie_goes_to_the_formula_listed_first() -> None:
    assert f.first_lowest(np.array([0.3, 0.1, 0.2, 0.1])) == 1


def test_picking_the_best_is_judged_on_people_who_had_no_say() -> None:
    """With pure noise, the best of many looks good in hindsight."""
    g = group(5, people=1500)
    rng = np.random.default_rng(1)
    level = rng.integers(0, 5, len(g.table)).astype(float)
    shared = rng.normal(size=(len(level), 1))
    columns = [
        np.column_stack([shared, rng.normal(size=(len(level), 2))])
        for _ in range(12)
    ]
    known = np.ones(len(level), dtype=bool)
    folds = p.folds_of(g.design, rng)
    every, best = f.grouped_errors(columns, level, g.design, known, folds)
    assert np.isfinite(every).all()
    weight = g.design.weight
    hindsight = np.average(every, axis=0, weights=weight).min()
    assert np.average(best, weights=weight) > hindsight
    # The errors of each formula equal plain cross-validation.
    plain = p.held_out_chances(
        {"a": columns[3]}, level, g.design, known, folds
    )
    np.testing.assert_allclose(every[:, 3], p.error_of(plain["a"], level))


def test_the_pick_ignores_the_answers_it_is_judged_on() -> None:
    g = group(6, people=1500)
    level = answers(g, 1 / 6, 2)
    shared = g.table[["male"]].to_numpy(float)
    columns = [f.formula_terms(shared, *ears(g), x) for x in f.GRID[::7]]
    known = np.ones(len(level), dtype=bool)
    folds = p.folds_of(g.design, np.random.default_rng(3))
    held = folds[g.design.unit] == 2
    changed = np.where(held, 4 - level, level)
    first = f.grouped_errors(columns, level, g.design, known, folds)
    second = f.grouped_errors(columns, changed, g.design, known, folds)
    picks = [
        (np.abs(every[held] - best[held, None]) < 1e-15).all(axis=0)
        for every, best in (first, second)
    ]
    assert picks[0].any()
    np.testing.assert_array_equal(*picks)


def test_the_inner_comparison_uses_the_survey_weights() -> None:
    """The nested result equals one worked out fold by fold."""
    g = group(7, people=1200)
    level = answers(g, 1 / 6, 3)
    weight = np.where(level > 0, 8.0, 0.3)
    design = Design(weight, g.design.stratum, g.design.unit)
    shared = g.table[["male"]].to_numpy(float)
    columns = [f.formula_terms(shared, *ears(g), x) for x in f.GRID[::6]]
    known = np.ones(len(level), dtype=bool)
    folds = p.folds_of(design, np.random.default_rng(3))
    fold = folds[design.unit]
    _, best = f.grouped_errors(columns, level, design, known, folds)
    for k in range(p.FOLDS):
        total = np.zeros(len(columns))
        for j in set(range(p.FOLDS)) - {k}:
            fitted, judged = (fold != k) & (fold != j), fold == j
            for i, terms in enumerate(columns):
                model = p.train({"m": terms}, level, design, fitted)["m"]
                loss = p.losses(terms[judged], *model, level[judged])
                total[i] += weight[judged] @ loss
        terms = columns[int(np.argmin(total))]
        model = p.train({"m": terms}, level, design, fold != k)["m"]
        np.testing.assert_allclose(
            best[fold == k],
            p.losses(terms[fold == k], *model, level[fold == k]),
        )


def test_rate_intervals_match_known_values() -> None:
    assert f.rate_interval(0, 1000) == pytest.approx((0, 0.00368), abs=1e-5)
    assert f.rate_interval(1000, 1000)[1] == 1.0
    low, high = f.rate_interval(500, 1000)
    assert (low, high) == pytest.approx((0.4686, 0.5314), abs=1e-4)
