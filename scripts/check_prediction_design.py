"""Tries the planned prediction test on invented and pilot answers.

The models are trained once on the real 2011-12 answers, as the plan
asks. Each run invents answers for the two later surveys from a known
truth and scores the trained models on them. A second check asks which
invented truths give pilot results like the real ones. Writes
results/prediction_design.json. The pilot part uses five folds of whole
sampling units and is exploratory.
"""

import itertools
import math
import os

# One thread each, so parallel runs neither compete nor vary.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy import stats

from ear_rule import ear_weight, surveys
from ear_rule.ear_weight import ALPHA
from ear_rule.hearing import LOW_FENCE, impairment
from ear_rule.ordinal import Design, FitError, Floats, fit_ordinal
from ear_rule.runs import WORKERS
from ear_rule.simulate import OLDEST_PILOT_AGE, World, draw, log_odds
from ear_rule.starting_level import hearing_effect
from run_simulations import RULE, prepare, save_runs

FORMULAS = {  # start in dB and the worse ear's share
    "25 dB, 5:1": (25.0, RULE),
    "15 dB, 5:1": (15.0, RULE),
    "25 dB, equal ears": (25.0, 0.5),
    "15 dB, equal ears": (15.0, 0.5),
}
REFERENCE, CHALLENGER = "25 dB, 5:1", "average and gap, 6 terms"
NO_HEARING, NOTHING = "sex and age only", "no predictors"
BANDS = (-10.0, 10.0, 20.0, 30.0, 45.0, 120.0)
WIDE_BANDS = (-10.0, 15.0, 35.0, 120.0)
AS_IN_PILOT = World(
    "score curve and a rise from 10 dB", RULE, tinnitus=True, high_tones=True
)
# Each truth, and a shift in overall frustration after the pilot, in log
# odds.
WORLDS = {
    "hearing has no effect": (
        World("ear curve", RULE, tinnitus=True, strength=0.0),
        0.0,
    ),
    "25 dB, 5:1": (World("score curve", RULE, tinnitus=True), 0.0),
    "25 dB, 5:1, and high tones": (
        World("score curve", RULE, tinnitus=True, high_tones=True),
        0.0,
    ),
    "25 dB, equal ears": (World("score curve", 0.5, tinnitus=True), 0.0),
    "15 dB, 5:1": (World("score curve from 15 dB", RULE, tinnitus=True), 0.0),
    "15 dB, equal ears": (
        World("score curve from 15 dB", 0.5, tinnitus=True),
        0.0,
    ),
    "as in the pilot": (AS_IN_PILOT, 0.0),
    "as in the pilot, half the effect": (
        World(
            "score curve and a rise from 10 dB",
            RULE,
            tinnitus=True,
            high_tones=True,
            strength=0.5,
        ),
        0.0,
    ),
    "as in the pilot, more frustration": (AS_IN_PILOT, 0.4),
    "as in the pilot, less frustration": (AS_IN_PILOT, -0.4),
    "gradual from 10 dB, 5:1": (
        World("ear curve", RULE, tinnitus=True, high_tones=True),
        0.0,
    ),
    "gradual from 10 dB, equal ears": (
        World("ear curve", 0.5, tinnitus=True, high_tones=True),
        0.0,
    ),
    # New settings go last, because the position sets the seed.
    "25 dB, 5:1, and high tones, more frustration": (
        World("score curve", RULE, tinnitus=True, high_tones=True),
        0.4,
    ),
}
BLOCK, FIRST_SEED, FOLDS, PILOT_BLOCK = 50, 80_000, 5, 10


def segments(level: Floats, edges: tuple[float, ...]) -> list[Floats]:
    """Return straight segments of a hearing level, per 10 dB."""
    return [
        (np.clip(level, low, high) - low) / 10
        for low, high in itertools.pairwise(edges)
    ]


def models(table: pd.DataFrame) -> dict[str, Floats]:
    """Return the columns of every model, each with sex and age."""
    better, worse = (
        table["better"].to_numpy(float),
        table["worse"].to_numpy(float),
    )
    decades = (
        np.minimum(table["age"].to_numpy(float), OLDEST_PILOT_AGE) - 45
    ) / 10
    shared = [table["male"].to_numpy(float), decades, decades**2]
    middle, gap = (better + worse) / 2, (worse - better) / 10
    formulas = {
        name: ear_weight.score_curve(better, worse, share, start)
        for name, (start, share) in FORMULAS.items()
    }
    hearing = {
        NO_HEARING: [],
        **formulas,
        "25 dB, free ear weight": [
            *formulas[REFERENCE],
            impairment(worse) / 10,
        ],
        "each ear, 10 terms": segments(better, BANDS)
        + segments(worse, BANDS),
        CHALLENGER: [*segments(middle, BANDS), gap],
        "average and gap, 4 terms": [*segments(middle, WIDE_BANDS), gap],
    }
    return {
        name: np.column_stack(shared + terms)
        for name, terms in hearing.items()
    }


def chance_above(terms: Floats, beta: Floats, cutoffs: Floats) -> Floats:
    """Return each person's chance of answering above each cutoff."""
    chance: Floats = 1 / (
        1 + np.exp(-((terms @ beta)[:, None] - cutoffs[None, :]))
    )
    return chance


def losses(
    terms: Floats, beta: Floats, cutoffs: Floats, level: Floats
) -> Floats:
    """Return each person's ranked probability score (low is good)."""
    if not np.isfinite(level).all():
        msg = "Every scored person needs an answer."
        raise ValueError(msg)
    above = chance_above(terms, beta, cutoffs)
    scores: Floats = ((above - (level[:, None] > np.arange(4))) ** 2).mean(
        axis=1
    )
    return scores


def survey_mean(
    design: Design, values: Floats, include: NDArray[np.bool_] | None = None
) -> tuple[Floats, Floats]:
    """Return the survey means of some columns and their covariance."""
    keep = np.ones(len(values), dtype=bool) if include is None else include
    if not np.isfinite(values[keep]).all():
        msg = "Every included person needs a value."
        raise ValueError(msg)
    weight = np.where(keep, design.weight, 0.0)
    filled = np.where(keep[:, None], values, 0.0)
    mean = weight @ filled / weight.sum()
    strata = design.stratum_of_units()
    totals = np.zeros((len(strata), values.shape[1]))
    np.add.at(
        totals, design.unit, weight[:, None] * (filled - mean) / weight.sum()
    )
    covariance = np.zeros((values.shape[1], values.shape[1]))
    for stratum in np.unique(strata):
        rows = totals[strata == stratum]
        if len(rows) < 2:
            msg = "A stratum has a single sampling unit."
            raise ValueError(msg)
        spread = rows - rows.mean(axis=0)
        covariance += len(rows) / (len(rows) - 1) * spread.T @ spread
    return mean, covariance


def limit_of(design: Design) -> float:
    """Return the one-sided 2.5% limit of t for a survey design."""
    return float(stats.t.ppf(1 - ALPHA, design.degrees_of_freedom()))


def share_kept(
    mean: Floats, covariance: Floats, limit: float
) -> tuple[float, float, float] | None:
    """Return the share of the improvement that the score keeps.

    The interval comes from Fieller's method.

    The inputs describe the score's and the challenger's improvement
    over sex and age. The share is missing unless the challenger's
    improvement is above zero beyond the limit.
    """
    top, bottom = mean
    a = bottom**2 - limit**2 * covariance[1, 1]
    if bottom <= 0 or a <= 0:
        return None
    b = top * bottom - limit**2 * covariance[0, 1]
    c = top**2 - limit**2 * covariance[0, 0]
    half = (b**2 - a * c) ** 0.5
    return float(top / bottom), float((b - half) / a), float((b + half) / a)


@cache
def stored() -> tuple[Any, ...]:
    """Return the surveys and the models trained on the real pilot."""
    pilot, level, groups = prepare()
    known = pilot.table["included"].to_numpy(bool) & np.isfinite(level)
    columns = models(pilot.table)
    fits = {
        name: fit_ordinal(terms, level, pilot.design, known)
        for name, terms in columns.items()
    }
    return (
        pilot,
        level,
        known,
        groups,
        [models(g.table) for g in groups],
        fits,
    )


@cache
def truth(name: str, survey: int) -> Floats:
    """Return the true log odds of one setting in one later survey."""
    pilot, level, _, groups, _, _ = stored()
    world, shift = WORLDS[name]
    odds: Floats = log_odds(world, pilot, level, groups[survey].table) + shift
    return odds


def score_once(
    name: str, survey: int, rng: np.random.Generator
) -> dict[str, Any]:
    """Invent one later survey and score the stored models on it."""
    _, _, _, groups, columns, fits = stored()
    group = groups[survey]
    level = draw(truth(name, survey), group.design.unit.astype(float), rng)
    loss = {
        m: losses(columns[survey][m], f.beta, f.thresholds, level)
        for m, f in fits.items()
    }
    others = [m for m in fits if m != REFERENCE]
    zero = group.table["worse"].to_numpy(float) <= LOW_FENCE
    gains = [loss[REFERENCE] - loss[m] for m in others]
    gains.append(np.where(zero, gains[others.index(CHALLENGER)], 0.0))
    mean, covariance = survey_mean(group.design, np.column_stack(gains))
    limit, error = limit_of(group.design), np.sqrt(np.diag(covariance))
    turn = np.zeros((2, len(mean)))  # the two improvements over sex and age
    turn[:, others.index(NO_HEARING)] = -1
    turn[1, others.index(CHALLENGER)] = 1
    try:
        main: bool | None = hearing_effect(group, level).above
    except (FitError, np.linalg.LinAlgError):
        main = None
    return {
        "gain": dict(zip([*others, "zero scores"], mean, strict=True)),
        "t": dict(zip([*others, "zero scores"], mean / error, strict=True)),
        "limit": limit,
        "main": main,
        "kept": share_kept(turn @ mean, turn @ covariance @ turn.T, limit),
    }


def score_block(
    task: tuple[str, int],
) -> tuple[str, list[list[dict[str, Any]]]]:
    """Score one block of invented surveys for one setting."""
    name, part = task
    rng = np.random.default_rng([FIRST_SEED, list(WORLDS).index(name), part])
    return name, [
        [score_once(name, s, rng) for s in (0, 1)] for _ in range(BLOCK)
    ]


def summary(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Return how often each row of the decision table was reached."""
    above = {m: [r["t"][m] > r["limit"] for r in runs] for m in runs[0]["t"]}
    below = {m: [r["t"][m] < -r["limit"] for r in runs] for m in runs[0]["t"]}
    passed = [r["main"] is True for r in runs]
    kept = [r["kept"] for r in runs if r["kept"] is not None]
    return {
        "gain_above_zero": {m: float(np.mean(v)) for m, v in above.items()},
        "gain_below_zero": {m: float(np.mean(v)) for m, v in below.items()},
        "mean_gain": {
            m: float(np.mean([r["gain"][m] for r in runs])) for m in above
        },
        "main_test_passes": float(np.mean(passed)),
        "main_test_failed_fits": sum(r["main"] is None for r in runs),
        "claim": float(np.mean(np.logical_and(passed, above[CHALLENGER]))),
        "share_kept_is_shown": len(kept) / len(runs),
        "typical_share_kept": float(np.median([k[0] for k in kept]))
        if kept
        else None,
        "typical_width_of_its_interval": (
            float(np.median([k[2] - k[1] for k in kept])) if kept else None
        ),
    }


def cross_validated(
    level: Floats, folds: NDArray[np.int64], names: tuple[str, ...]
) -> dict[str, Floats]:
    """Return each person's error from models that never saw them.

    Training leaves out the whole fold that holds the person's sampling
    unit.
    """
    pilot, _, known, *_ = stored()
    fold = folds[pilot.design.unit]
    columns = models(pilot.table)
    result = {name: np.full(len(level), np.nan) for name in names}
    for k in range(FOLDS):
        train, held = known & (fold != k), known & (fold == k)
        for name in names:
            if name == NOTHING:
                weight, answers = pilot.design.weight[train], level[train]
                share = np.array(
                    [
                        np.average(answers > c, weights=weight)
                        for c in range(4)
                    ]
                )
                fitted = np.zeros(1), np.log((1 - share) / share)
                terms = np.zeros((int(held.sum()), 1))
            else:
                fit = fit_ordinal(columns[name], level, pilot.design, train)
                fitted, terms = (
                    (fit.beta, fit.thresholds),
                    columns[name][held],
                )
            result[name][held] = losses(terms, *fitted, level[held])
    return result


def folds_of(rng: np.random.Generator) -> NDArray[np.int64]:
    """Return a fold for every sampling unit of the pilot."""
    return rng.permutation(len(stored()[0].design.stratum_of_units())) % FOLDS


def pilot_split(split: int) -> dict[str, Any]:
    """Return each model's pilot gain for one way to form folds."""
    pilot, level, known, *_ = stored()
    names = (*models(pilot.table), NOTHING)
    loss = cross_validated(
        level, folds_of(np.random.default_rng([FIRST_SEED, split])), names
    )
    zero = pilot.table["worse"].to_numpy(float) <= LOW_FENCE
    others = [m for m in names if m != REFERENCE]
    gain = np.column_stack([loss[REFERENCE] - loss[m] for m in others])
    inside, outside = (np.where(f[:, None], gain, 0.0) for f in (zero, ~zero))
    limit, result = limit_of(pilot.design), {}
    for label, values in (
        ("all", gain),
        ("zero scores", inside),
        ("other scores", outside),
    ):
        mean, covariance = survey_mean(pilot.design, values, known)
        error = np.sqrt(np.diag(covariance))
        result[label] = {
            m: {
                "gain": mean[i],
                "low": mean[i] - limit * error[i],
                "high": mean[i] + limit * error[i],
            }
            for i, m in enumerate(others)
        }
    hearing = np.column_stack(
        [loss[NO_HEARING] - loss[m] for m in (REFERENCE, CHALLENGER)]
    )
    mean, covariance = survey_mean(pilot.design, hearing, known)
    error_of_score = survey_mean(
        pilot.design, loss[REFERENCE][:, None], known
    )[0][0]
    return {
        "gains": result,
        "kept": share_kept(mean, covariance, limit),
        "error_of_the_score": error_of_score,
    }


def pilot_trial(
    pool: ProcessPoolExecutor, splits: int = 20
) -> dict[str, Any]:
    """Return the pilot gains over several ways to form folds.

    The first way is reported in full, and the others as averages.
    """
    found = list(pool.map(pilot_split, range(splits)))
    average = {
        label: {
            m: float(np.mean([f["gains"][label][m]["gain"] for f in found]))
            for m in every
        }
        for label, every in found[0]["gains"].items()
    }
    spread = {
        m: [
            fn(f["gains"]["all"][m]["gain"] for f in found)
            for fn in (min, max)
        ]
        for m in found[0]["gains"]["all"]
    }
    without, challenger = (
        average["all"][NO_HEARING],
        average["all"][CHALLENGER],
    )
    return {
        "splits": splits,
        "average": average,
        "range": spread,
        "average_share_kept": -without / (challenger - without),
        "first_split": found[0],
    }


def like_pilot(task: tuple[str, int]) -> tuple[str, list[list[float]]]:
    """Return what the pilot analyses find in invented answers."""
    name, part = task
    pilot, real, known, *_ = stored()
    rng = np.random.default_rng(
        [FIRST_SEED, 1, list(WORLDS).index(name), part]
    )
    odds = np.nan_to_num(log_odds(WORLDS[name][0], pilot, real, pilot.table))
    found = []
    for _ in range(PILOT_BLOCK):
        answers = np.where(
            known, draw(odds, pilot.design.unit.astype(float), rng), np.nan
        )
        names = (NO_HEARING, REFERENCE, CHALLENGER)
        loss = cross_validated(answers, folds_of(rng), names)
        mean = survey_mean(
            pilot.design, np.column_stack([loss[m] for m in names]), known
        )[0]
        effects = [
            hearing_effect(pilot, answers, adjusted=a).value
            for a in (False, True)
        ]
        found.append([*effects, mean[0] - mean[1], mean[1] - mean[2]])
    return name, found


def main(
    runs: int, pilot_runs: int = 200
) -> tuple[dict[str, Any], dict[str, int]]:
    """Run the simulations and the pilot trial."""
    scored: dict[str, list[list[dict[str, Any]]]] = {
        name: [] for name in WORLDS
    }
    resembling: dict[str, list[list[float]]] = {
        n: [] for n, (_, s) in WORLDS.items() if s == 0
    }
    with ProcessPoolExecutor(WORKERS) as pool:
        for name, results in pool.map(
            score_block,
            [(n, part) for part in range(runs // BLOCK) for n in WORLDS],
        ):
            scored[name] += results
        for name, found in pool.map(
            like_pilot,
            [
                (n, p)
                for p in range(pilot_runs // PILOT_BLOCK)
                for n in resembling
            ],
        ):
            resembling[name] += found
        pilot = pilot_trial(pool)
    labels = (
        "odds_ratio_main",
        "odds_ratio_adjusted",
        "gain_of_the_score",
        "challenger_gain",
    )
    changes: list[Callable[[float], float]] = [
        math.exp,
        math.exp,
        float,
        float,
    ]
    result: dict[str, Any] = {
        "runs": runs,
        "pilot_runs": pilot_runs,
        "first_seed": FIRST_SEED,
        "simulated": {
            survey.name: {
                name: summary([run[i] for run in scored[name]])
                for name in WORLDS
            }
            for i, survey in enumerate(surveys.CONFIRMATION)
        },
        "invented_pilots": {
            name: {
                label: {
                    "typical": change(float(np.mean(values))),
                    "from": change(float(np.quantile(values, 0.025))),
                    "to": change(float(np.quantile(values, 0.975))),
                }
                for label, values, change in zip(
                    labels,
                    np.array(found).T,
                    changes,
                    strict=True,
                )
            }
            for name, found in resembling.items()
        },
        "pilot": pilot,
    }
    finished = sum(len(found) for found in scored.values())
    invented = sum(len(found) for found in resembling.values())
    requested = runs * len(scored) + pilot_runs * len(resembling)
    # A failed fit stops the script, except in question 1, where it is
    # one of the conclusions and is counted here.
    return result, {
        "requested": requested,
        "finished": finished + invented,
        "failed": 0,
        "main_tests_that_failed_to_fit": sum(
            setting["main_test_failed_fits"]
            for survey in result["simulated"].values()
            for setting in survey.values()
        ),
    }


if __name__ == "__main__":
    save_runs("prediction_design", FIRST_SEED, BLOCK, main)
