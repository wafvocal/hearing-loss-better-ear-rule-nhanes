"""Checks the planned prediction comparison on invented answers, then tries it on the pilot.

Each run invents answers for all three surveys from a known truth, fits every model on 2011-12 and
scores the later surveys once. Writes results/prediction_design.json. The pilot part uses five
folds of whole sampling units and is exploratory.
"""

import itertools
import json
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from typing import Any

import numpy as np
import pandas as pd
from run_simulations import DATA, RULE, prepare
from scipy import stats

from ear_rule import ear_weight, surveys
from ear_rule.ear_weight import ALPHA, SCORE_KNOTS
from ear_rule.ordinal import Floats, fit_ordinal
from ear_rule.simulate import OLDEST_PILOT_AGE, World, draw, log_odds
from ear_rule.starting_level import hearing_effect

FORMULAS = {  # start in dB and the worse ear's share
    "25 dB, 5:1": (25.0, RULE),
    "15 dB, 5:1": (15.0, RULE),
    "25 dB, equal ears": (25.0, 0.5),
    "15 dB, equal ears": (15.0, 0.5),
}
REFERENCE = "25 dB, 5:1"
BANDS = (-10.0, 10.0, 20.0, 30.0, 45.0, 120.0)
WIDE_BANDS = (-10.0, 15.0, 35.0, 120.0)
WORLDS = {
    "hearing has no effect": World("ear curve", RULE, tinnitus=True, strength=0.0),
    "25 dB, 5:1": World("score curve", RULE, tinnitus=True),
    "15 dB, 5:1": World("starts at 15 dB", RULE, tinnitus=True),
    "25 dB, equal ears": World("score curve", 0.5, tinnitus=True),
    "15 dB, equal ears": World("starts at 15 dB", 0.5, tinnitus=True),
    "gradual from 10 dB, 5:1": World("ear curve", RULE, tinnitus=True, high_tones=True),
    "the same at 70% strength": World(
        "ear curve", RULE, tinnitus=True, high_tones=True, strength=0.7
    ),
    "gradual from 10 dB, equal ears": World("ear curve", 0.5, tinnitus=True, high_tones=True),
}
BLOCK, FIRST_SEED, FOLDS = 50, 80_000, 5


def segments(level: Floats, edges: tuple[float, ...]) -> list[Floats]:
    """Return straight segments of a hearing level, in units of 10 dB."""
    return [(np.clip(level, low, high) - low) / 10 for low, high in itertools.pairwise(edges)]


def formula_curve(better: Floats, worse: Floats, start: float, share: float) -> list[Floats]:
    """Return a two-ear score with its own response curve, in units of 10 points."""
    ears = [np.clip(1.5 * (ear - start), 0, 100) for ear in (better, worse)]
    score = (1 - share) * ears[0] + share * ears[1]
    return [score / 10, *(np.maximum(score - knot, 0) / 10 for knot in SCORE_KNOTS)]


def models(table: pd.DataFrame) -> dict[str, Floats]:
    """Return the columns of every model; all of them include sex and age."""
    better, worse = table["better"].to_numpy(float), table["worse"].to_numpy(float)
    decades = (np.minimum(table["age"].to_numpy(float), OLDEST_PILOT_AGE) - 45) / 10
    shared = [table["male"].to_numpy(float), decades, decades**2]
    middle, gap = (better + worse) / 2, (worse - better) / 10
    hearing = {
        "sex and age only": [],
        **{name: formula_curve(better, worse, *value) for name, value in FORMULAS.items()},
        "each ear, 10 terms": segments(better, BANDS) + segments(worse, BANDS),
        "average and gap, 6 terms": [*segments(middle, BANDS), gap],
        "average and gap, 4 terms": [*segments(middle, WIDE_BANDS), gap],
    }
    return {name: np.column_stack(shared + terms) for name, terms in hearing.items()}


def losses(terms: Floats, beta: Floats, cutoffs: Floats, level: Floats) -> Floats:
    """Return each person's ranked probability score, where lower is better."""
    above = 1 / (1 + np.exp(-((terms @ beta)[:, None] - cutoffs[None, :])))
    scores: Floats = ((above - (level[:, None] > np.arange(4))) ** 2).mean(axis=1)
    return scores


def weighted_mean(table: pd.DataFrame, values: Floats) -> tuple[float, float]:
    """Return a survey mean and its standard error from sampling-unit totals."""
    weight = table["weight"].to_numpy(float)
    mean = float(np.average(values, weights=weight))
    score = pd.Series(weight * (values - mean) / weight.sum())
    totals = score.groupby([table["stratum"].to_numpy(), table["unit"].to_numpy()]).sum()
    by_stratum = totals.groupby(level=0)
    size = by_stratum.size()
    return mean, float((size / (size - 1) * by_stratum.var(ddof=0) * size).sum() ** 0.5)


@cache
def setting(name: str) -> tuple[Any, ...]:
    """Return the groups, their model columns and the true log odds of one world."""
    pilot, level, groups = prepare()
    every = (pilot, *groups)
    known = pilot.table["included"].to_numpy(bool) & np.isfinite(level)
    odds = [log_odds(WORLDS[name], pilot, level, group.table) for group in every]
    return every, [models(group.table) for group in every], odds, known


def one_run(name: str, rng: np.random.Generator) -> list[dict[str, Any]]:
    """Invent answers, fit on 2011-12 and score each later survey once."""
    every, columns, odds, known = setting(name)
    pilot = every[0]
    answers = draw(odds[0], pilot.design.unit.astype(float), rng)
    answers = np.where(known, answers, np.nan)
    fits = {
        model: fit_ordinal(terms, answers, pilot.design, known)
        for model, terms in columns[0].items()
    }
    results = []
    for group, terms, truth in zip(every[1:], columns[1:], odds[1:], strict=True):
        level = draw(truth, group.design.unit.astype(float), rng)
        loss = {m: losses(terms[m], f.beta, f.thresholds, level) for m, f in fits.items()}
        means = {m: weighted_mean(group.table, value)[0] for m, value in loss.items()}
        limit = stats.t.ppf(1 - ALPHA, group.design.degrees_of_freedom())
        gains = {}
        for model in fits:
            if model != REFERENCE:
                gain, error = weighted_mean(group.table, loss[REFERENCE] - loss[model])
                gains[model] = (gain, gain / error > limit)
        best = min(FORMULAS, key=lambda m: means[m])
        main = hearing_effect(group, level).above
        results.append({"gains": gains, "best": best, "main": main})
    return results


def block(task: tuple[str, int]) -> tuple[str, list[list[dict[str, Any]]]]:
    """Run one block of one world."""
    name, part = task
    rng = np.random.default_rng([FIRST_SEED, list(WORLDS).index(name), part])
    return name, [one_run(name, rng) for _ in range(BLOCK)]


def summary(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Return how often each model beat the formula and which formula looked best."""
    chosen = "average and gap, 6 terms"
    return {
        "share_of_runs_with_a_gain": {
            m: float(np.mean([r["gains"][m][1] for r in runs])) for m in runs[0]["gains"]
        },
        "mean_gain": {
            m: float(np.mean([r["gains"][m][0] for r in runs])) for m in runs[0]["gains"]
        },
        "main_test_passes": float(np.mean([r["main"] for r in runs])),
        "main_test_and_chosen_gain": float(
            np.mean([r["main"] and r["gains"][chosen][1] for r in runs])
        ),
        "best_formula": {f: Counter(r["best"] for r in runs)[f] / len(runs) for f in FORMULAS},
    }


def pilot_trial(splits: int = 20) -> dict[str, Any]:
    """Return each model's gain over the formula on the pilot, by five-fold cross-validation."""
    pilot, level, _ = prepare()
    table = pilot.table
    known = table["included"].to_numpy(bool) & np.isfinite(level)
    columns = models(table)
    codes, units = pd.factorize(
        pd.MultiIndex.from_arrays([table["stratum"], table["unit"]]), sort=True
    )
    zero = ear_weight.Group.prepare(table, surveys.PILOT).table["worse"].to_numpy(float) <= 25
    gains: dict[str, list[float]] = {m: [] for m in columns if m != REFERENCE}
    first: dict[str, Any] = {}
    for split in range(splits):
        order = np.random.default_rng([FIRST_SEED, split]).permutation(len(units))
        fold = (order % FOLDS)[codes]
        loss = {m: np.full(len(level), np.nan) for m in columns}
        for model, terms in columns.items():
            for k in range(FOLDS):
                fit = fit_ordinal(terms, level, pilot.design, known & (fold != k))
                held = known & (fold == k)
                loss[model][held] = losses(terms[held], fit.beta, fit.thresholds, level[held])
        people = table[known]
        for model, values in gains.items():
            difference = (loss[REFERENCE] - loss[model])[known]
            mean, error = weighted_mean(people, difference)
            values.append(mean)
            if split == 0:
                inside = np.where(zero[known], difference, 0.0)
                first[model] = {
                    "gain": mean,
                    "error": error,
                    "from_zero_scores": weighted_mean(people, inside)[0],
                }
        if split == 0:
            first["loss_of_the_formula"] = weighted_mean(people, loss[REFERENCE][known])[0]
    return {
        "first_split": first,
        "mean_gain_over_splits": {m: float(np.mean(v)) for m, v in gains.items()},
        "range_over_splits": {m: [min(v), max(v)] for m, v in gains.items()},
        "splits": splits,
    }


def main(runs: int) -> None:
    """Run the simulations and the pilot trial, then save both."""
    if runs < BLOCK or runs % BLOCK:
        msg = f"The number of runs must be a multiple of {BLOCK}, so that every run is counted."
        raise ValueError(msg)
    collected: dict[str, list[list[dict[str, Any]]]] = {name: [] for name in WORLDS}
    tasks = [(name, part) for part in range(runs // BLOCK) for name in WORLDS]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 4)) as pool:
        trial = pool.submit(pilot_trial)
        for name, results in pool.map(block, tasks):
            collected[name] += results
        result = {
            "runs": runs,
            "first_seed": FIRST_SEED,
            "simulated": {
                survey.name: {
                    name: summary([run[i] for run in collected[name]]) for name in WORLDS
                }
                for i, survey in enumerate(surveys.CONFIRMATION)
            },
            "pilot": trial.result(),
        }
    out = DATA.parents[1] / "results" / "prediction_design.json"
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
