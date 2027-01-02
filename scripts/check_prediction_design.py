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
from numpy.typing import NDArray
from scipy import stats

from ear_rule import surveys
from ear_rule.hearing import LOW_FENCE
from ear_rule.ordinal import FitError, Floats
from ear_rule.prediction import (
    CHALLENGER,
    NO_HEARING,
    NOTHING,
    REFERENCE,
    Model,
    error_of,
    folds_of,
    gains_of,
    held_out_chances,
    limit_of,
    losses,
    models,
    recalibrated,
    share_kept,
    survey_mean,
    train,
)
from ear_rule.question_two import Conclusion, conclude
from ear_rule.runs import WORKERS
from ear_rule.simulate import World, draw, log_odds
from ear_rule.starting_level import hearing_effect
from run_simulations import RULE, prepare, save_runs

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
BLOCK, FIRST_SEED, PILOT_BLOCK = 50, 80_000, 10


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


def trained(name: str, rng: np.random.Generator) -> dict[str, Model]:
    """Invent a pilot from one setting and train every model on it.

    Only the people who answered in the real pilot get an answer. The
    shift in overall frustration applies to the later surveys alone.
    """
    pilot, _, known, _, _, columns = stored()
    units = pilot.design.unit.astype(float)
    answers = np.where(known, draw(pilot_truth(name), units, rng), np.nan)
    return train(columns, answers, pilot.design, known)


def score_once(
    name: str, survey: int, fits: dict[str, Model], rng: np.random.Generator
) -> dict[str, Any]:
    """Invent one later survey and score the trained models on it."""
    _, _, _, groups, columns, _ = stored()
    group = groups[survey]
    level = draw(truth(name, survey), group.design.unit.astype(float), rng)
    fold = folds_of(group.design, rng)[group.design.unit]
    raw = {m: losses(columns[survey][m], *f, level) for m, f in fits.items()}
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
    claimed = [
        conclude(
            x[CHALLENGER] > c, x[CHALLENGER] < -c, r["main"], r["adjusted"]
        )
        is Conclusion.BETTER
        for r, (x, c) in zip(runs, zip(t, limit, strict=True), strict=True)
    ]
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
        "claim": float(np.mean(claimed)),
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
    """Return each person's error under models that never saw them."""
    pilot, _, known, _, _, columns = stored()
    chances = held_out_chances(
        {m: columns[m] for m in names if m != NOTHING},
        level,
        pilot.design,
        known,
        folds,
    )
    result = {m: np.full(len(level), np.nan) for m in names}
    for m in names:
        result[m][known] = error_of(chances[m][known], level[known])
    return result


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
