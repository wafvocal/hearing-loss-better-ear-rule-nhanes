"""Tries the planned prediction test on invented and pilot answers.

The real analysis trains the models once on the 2011-12 answers and
scores them on a later survey. Each run here invents a pilot and a later
survey from the same known truth, trains the models on the invented
pilot and scores them on the invented later survey, both as trained and
with their cutoffs refitted on the later survey by cross-fitting. A
second check asks which invented truths give pilot results like the
real ones. Writes results/prediction_design.json. The pilot part uses
five folds of whole sampling units and is exploratory.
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
from scipy import special, stats

from ear_rule import ear_weight, surveys
from ear_rule.ear_weight import ALPHA
from ear_rule.hearing import LOW_FENCE, impairment
from ear_rule.ordinal import Design, Fit, FitError, Floats, fit_ordinal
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


def refit_cutoffs(
    link: Floats, level: Floats, weight: Floats, start: Floats
) -> Floats:
    """Return the four cutoffs that best fit the answers, slopes fixed.

    ``link`` is each person's linear predictor from the trained model.
    Newton steps from ``start`` maximize the weighted likelihood; each
    answer involves only the cutoffs on either side of it, so the
    second derivatives form a band.
    """
    codes = level.astype(np.int64)
    below, above = codes - 1, codes  # the cutoffs on either side

    def likelihood(cut: Floats) -> tuple[float, Floats, Floats, Floats]:
        edges = np.concatenate([[-np.inf], cut, [np.inf]])
        low = special.expit(link - edges[codes])
        high = special.expit(link - edges[codes + 1])
        return float(weight @ np.log(low - high)), low, high, low - high

    cut = start.astype(float).copy()
    value, low, high, chance = likelihood(cut)
    for _ in range(50):
        s_low, s_high = low * (1 - low), high * (1 - high)
        has_low, has_high = below >= 0, above <= 3
        w = weight / chance
        gradient = np.bincount(
            below[has_low], -(w * s_low)[has_low], minlength=4
        ) + np.bincount(above[has_high], (w * s_high)[has_high], minlength=4)
        w2 = weight / chance**2
        curve_low = (s_low * (1 - 2 * low) * chance - s_low**2) * w2
        curve_high = (-s_high * (1 - 2 * high) * chance - s_high**2) * w2
        hessian = np.diag(
            np.bincount(below[has_low], curve_low[has_low], minlength=4)
            + np.bincount(above[has_high], curve_high[has_high], minlength=4)
        )
        both = has_low & has_high
        cross = np.bincount(
            below[both], (s_low * s_high * w2)[both], minlength=4
        )[:3]
        hessian += np.diag(cross, 1) + np.diag(cross, -1)
        step = np.linalg.solve(hessian, -gradient)
        size = 1.0
        while True:
            trial = cut + size * step
            if (np.diff(trial) > 0).all():
                found = likelihood(trial)
                if found[0] >= value - 1e-12:
                    break
            size /= 2
            if size < 1e-6:
                return cut
        cut, (value, low, high, chance) = trial, found
        if float(np.max(np.abs(size * step))) < 1e-8:
            break
    return cut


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
    """Return the surveys and the model columns of each."""
    pilot, level, groups = prepare()
    known = pilot.table["included"].to_numpy(bool) & np.isfinite(level)
    return (
        pilot,
        level,
        known,
        groups,
        [models(g.table) for g in groups],
        models(pilot.table),
    )


@cache
def truth(name: str, survey: int) -> Floats:
    """Return the true log odds of one setting in one later survey."""
    pilot, level, _, groups, _, _ = stored()
    world, shift = WORLDS[name]
    odds: Floats = log_odds(world, pilot, level, groups[survey].table) + shift
    return odds


@cache
def pilot_truth(name: str) -> Floats:
    """Return the true log odds of one setting in the pilot."""
    pilot, level, *_ = stored()
    odds: Floats = np.nan_to_num(
        log_odds(WORLDS[name][0], pilot, level, pilot.table)
    )
    return odds


def trained(name: str, rng: np.random.Generator) -> dict[str, Fit]:
    """Invent a pilot from one setting and train every model on it.

    Only the people who answered in the real pilot get an answer. The
    shift in overall frustration applies to the later surveys alone.
    """
    pilot, _, known, _, _, columns = stored()
    units = pilot.design.unit.astype(float)
    answers = np.where(known, draw(pilot_truth(name), units, rng), np.nan)
    return {
        m: fit_ordinal(terms, answers, pilot.design, known)
        for m, terms in columns.items()
    }


def recalibrated(
    terms: Floats, fit: Fit, level: Floats, design: Design, fold: Floats
) -> Floats:
    """Return each person's error after refitting the cutoffs.

    The cutoffs are refitted on the other folds of the same survey, so
    nobody is scored by cutoffs fitted to their own answer.
    """
    link = terms @ fit.beta
    found = np.empty(len(level))
    for k in range(FOLDS):
        train, held = fold != k, fold == k
        cutoffs = refit_cutoffs(
            link[train], level[train], design.weight[train], fit.thresholds
        )
        found[held] = losses(terms[held], fit.beta, cutoffs, level[held])
    return found


def gains_of(
    loss: dict[str, Floats], zero: NDArray[np.bool_], design: Design
) -> dict[str, Any]:
    """Return each model's gain over the score, with its t and share."""
    others = [m for m in loss if m != REFERENCE]
    gains = [loss[REFERENCE] - loss[m] for m in others]
    gains.append(np.where(zero, gains[others.index(CHALLENGER)], 0.0))
    mean, covariance = survey_mean(design, np.column_stack(gains))
    limit, error = limit_of(design), np.sqrt(np.diag(covariance))
    turn = np.zeros((2, len(mean)))  # the two improvements over sex and age
    turn[:, others.index(NO_HEARING)] = -1
    turn[1, others.index(CHALLENGER)] = 1
    return {
        "gain": dict(zip([*others, "zero scores"], mean, strict=True)),
        "t": dict(zip([*others, "zero scores"], mean / error, strict=True)),
        "kept": share_kept(turn @ mean, turn @ covariance @ turn.T, limit),
    }


def score_once(
    name: str, survey: int, fits: dict[str, Fit], rng: np.random.Generator
) -> dict[str, Any]:
    """Invent one later survey and score the trained models on it."""
    _, _, _, groups, columns, _ = stored()
    group = groups[survey]
    level = draw(truth(name, survey), group.design.unit.astype(float), rng)
    fold = folds_of(group.design, rng)[group.design.unit]
    raw = {
        m: losses(columns[survey][m], f.beta, f.thresholds, level)
        for m, f in fits.items()
    }
    refitted = {
        m: recalibrated(columns[survey][m], f, level, group.design, fold)
        for m, f in fits.items()
    }
    zero = group.table["worse"].to_numpy(float) <= LOW_FENCE
    passes: list[bool | None] = []
    for adjusted in (False, True):
        try:
            passes.append(hearing_effect(group, level, adjusted).above)
        except (FitError, np.linalg.LinAlgError):
            passes.append(None)
    return {
        "raw": gains_of(raw, zero, group.design),
        "recalibrated": gains_of(refitted, zero, group.design),
        "limit": limit_of(group.design),
        "main": passes[0],
        "adjusted": passes[1],
    }


def score_block(
    task: tuple[str, int],
) -> tuple[str, list[list[dict[str, Any]]]]:
    """Score one block of invented pilots and later surveys."""
    name, part = task
    rng = np.random.default_rng([FIRST_SEED, list(WORLDS).index(name), part])
    found = []
    for _ in range(BLOCK):
        fits = trained(name, rng)
        found.append([score_once(name, s, fits, rng) for s in (0, 1)])
    return name, found


def rates(runs: list[dict[str, Any]], kind: str) -> dict[str, Any]:
    """Return how often each gain of one kind passed either way."""
    t = [r[kind]["t"] for r in runs]
    limit = [r["limit"] for r in runs]
    passed = [r["main"] is True for r in runs]
    # The tests run in a fixed order: main, adjusted, then prediction.
    in_order = [r["main"] is True and r["adjusted"] is True for r in runs]
    pairs = list(zip(t, limit, strict=True))
    above = {m: [x[m] > c for x, c in pairs] for m in t[0]}
    below = {m: [x[m] < -c for x, c in pairs] for m in t[0]}
    kept = [r[kind]["kept"] for r in runs if r[kind]["kept"] is not None]
    return {
        "gain_above_zero": {m: float(np.mean(v)) for m, v in above.items()},
        "gain_below_zero": {m: float(np.mean(v)) for m, v in below.items()},
        "mean_gain": {
            m: float(np.mean([r[kind]["gain"][m] for r in runs]))
            for m in above
        },
        "claim": float(np.mean(np.logical_and(in_order, above[CHALLENGER]))),
        "claim_if_the_main_test_alone_passes": float(
            np.mean(np.logical_and(passed, above[CHALLENGER]))
        ),
        "share_kept_is_shown": len(kept) / len(runs),
        "typical_share_kept": float(np.median([k[0] for k in kept]))
        if kept
        else None,
        "typical_width_of_its_interval": (
            float(np.median([k[2] - k[1] for k in kept])) if kept else None
        ),
    }


def summary(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Return the decision table's rates, recalibrated gain first.

    The plan's claim rests on the recalibrated gain; the gain of the
    models as trained is reported beside it.
    """
    passed = [r["main"] is True for r in runs]
    return {
        "main_test_passes": float(np.mean(passed)),
        "adjusted_version_passes_too": float(
            np.mean(
                [
                    p and r["adjusted"] is True
                    for p, r in zip(passed, runs, strict=True)
                ]
            )
        ),
        "main_test_failed_fits": sum(r["main"] is None for r in runs),
        "recalibrated": rates(runs, "recalibrated"),
        "as_trained": rates(runs, "raw"),
    }


def compatible(found: list[list[float]], real: Floats) -> dict[str, Any]:
    """Return how far the real pilot lies from the invented ones.

    The distance weighs the four figures by how they vary and move
    together in the invented pilots. A real pilot inside the region that
    holds 95% of such pilots counts as compatible.
    """
    values = np.array(found)
    gap = real - values.mean(axis=0)
    distance = float(gap @ np.linalg.solve(np.cov(values.T), gap))
    return {
        "distance": distance,
        "compatible": distance < float(stats.chi2.ppf(0.95, len(real))),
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


def folds_of(design: Design, rng: np.random.Generator) -> NDArray[np.int64]:
    """Return a fold for every sampling unit.

    The units are dealt out in turn, a stratum at a time and in random
    order, so the units of a stratum go to different folds and the folds
    hold about as many units each.
    """
    strata = design.stratum_of_units()
    fold = np.empty(len(strata), dtype=np.int64)
    turn = int(rng.integers(FOLDS))
    for stratum in rng.permutation(np.unique(strata)):
        units = rng.permutation(np.flatnonzero(strata == stratum))
        fold[units] = (turn + np.arange(len(units))) % FOLDS
        turn += len(units)
    return fold


def pilot_split(split: int) -> dict[str, Any]:
    """Return each model's pilot gain for one way to form folds."""
    pilot, level, known, *_ = stored()
    names = (*models(pilot.table), NOTHING)
    loss = cross_validated(
        level,
        folds_of(pilot.design, np.random.default_rng([FIRST_SEED, split])),
        names,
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
        loss = cross_validated(answers, folds_of(pilot.design, rng), names)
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
    # The real pilot's figures, found the same way as the invented ones:
    # log odds ratios and one way of forming folds.
    base, level, *_ = stored()
    first = pilot["first_split"]["gains"]["all"]
    real = np.array(
        [
            *(
                hearing_effect(base, level, adjusted=a).value
                for a in (False, True)
            ),
            -first[NO_HEARING]["gain"],
            first[CHALLENGER]["gain"],
        ]
    )
    for name, found in resembling.items():
        result["invented_pilots"][name]["real_pilot"] = compatible(
            found, real
        )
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
