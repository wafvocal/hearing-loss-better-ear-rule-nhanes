"""Checks how often the best predictor is the true formula.

Each run invents answers for 2011-12 and 2015-16 from a known truth. The
four formulas are trained on the invented pilot and compared in two
ways: by their error on the invented 2015-16 survey, and by five-fold
cross-validation within the pilot. Writes results/formula_recovery.json.
"""

import os

# One thread each, so parallel runs neither compete nor vary.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from typing import Any

import numpy as np

from check_prediction_design import cross_validated, stored
from ear_rule.formulas import (
    average_chance,
    excess_errors,
    first_lowest,
    rate_interval,
)
from ear_rule.ordinal import FitError, Floats
from ear_rule.prediction import (
    FOLDS,
    FORMULAS,
    REFERENCE,
    folds_of,
    losses,
    models,
    recalibrated,
    survey_mean,
    train,
)
from ear_rule.runs import WORKERS
from ear_rule.simulate import World, draw, log_odds
from run_simulations import RULE, save_runs

WORLDS = {
    "25 dB, 5:1": World("score curve", RULE, tinnitus=True),
    "15 dB, 5:1": World("score curve from 15 dB", RULE, tinnitus=True),
    "25 dB, equal ears": World("score curve", 0.5, tinnitus=True),
    "15 dB, equal ears": World("score curve from 15 dB", 0.5, tinnitus=True),
    "as in the pilot, 5:1": World(
        "score curve and a rise from 10 dB", RULE, tinnitus=True
    ),
    "as in the pilot, 5:1, and high tones": World(
        "score curve and a rise from 10 dB",
        RULE,
        tinnitus=True,
        high_tones=True,
    ),
    "gradual from 10 dB, 5:1": World("ear curve", RULE, tinnitus=True),
    "gradual from 10 dB, 5:1, and high tones": World(
        "ear curve", RULE, tinnitus=True, high_tones=True
    ),
}
NAMES = tuple(FORMULAS)
BLOCK, FIRST_SEED = 25, 90_000
FOLD_SEED = 80_000  # the grouping the plan names for refitting
REDRAWS = 2000  # for intervals of the chances that a pick is right
WAYS = {
    "later survey": "picked_on_later_survey",
    "refitted": "picked_with_refitted_cutoffs",
    "cross-validation": "picked_by_cross_validation",
}
CROSS_VALIDATED_BLOCKS = 8  # the first blocks also cross-validate


@cache
def setting(name: str) -> tuple[Floats, Floats, Floats]:
    """Return the true log odds in two surveys.

    The last part is the true chance, in 2015-16, of an answer above
    each cutoff.
    """
    pilot, level, _, groups, _, _ = stored()
    odds = [
        log_odds(WORLDS[name], pilot, level, g.table)
        for g in (pilot, groups[0])
    ]
    return np.nan_to_num(odds[0]), odds[1], average_chance(odds[1])


def one_run(
    name: str, rng: np.random.Generator, cross_validate: bool
) -> dict[str, Any] | None:
    """Return the formulas picked in one run, or None if a fit fails."""
    pilot, _, known, groups, columns, _ = stored()
    early, late, chance = setting(name)
    answers = np.where(
        known, draw(early, pilot.design.unit.astype(float), rng), np.nan
    )
    later = draw(late, groups[0].design.unit.astype(float), rng)
    terms = models(pilot.table)
    try:
        fits = train(
            {m: terms[m] for m in NAMES}, answers, pilot.design, known
        )
        folded = (
            cross_validated(answers, folds_of(pilot.design, rng), NAMES)
            if cross_validate
            else None
        )
    except (FitError, np.linalg.LinAlgError):
        return None
    design = groups[0].design
    loss = np.column_stack(
        [losses(columns[0][m], *f, later) for m, f in fits.items()]
    )
    expected = excess_errors(columns[0], fits, chance, design)
    least = float(np.min(expected))
    # A stable order keeps the formula listed first ahead in a tie.
    order = np.argsort(survey_mean(design, loss)[0], kind="stable")
    # The same pick after refitting the cutoffs, as question 2 does. Its
    # folds have a generator of their own, so the answers stay the same.
    fold = folds_of(design, np.random.default_rng(FOLD_SEED))[design.unit]
    refitted = np.column_stack(
        [
            recalibrated(columns[0][m], f, later, design, fold)
            for m, f in fits.items()
        ]
    )
    again = first_lowest(survey_mean(design, refitted)[0])
    gap, spread = survey_mean(
        design, (loss[:, order[1]] - loss[:, order[0]])[:, None]
    )
    result = {
        "later survey": int(order[0]),
        "regret": float(expected[order[0]] - least),
        "close": bool(gap[0] < spread[0, 0] ** 0.5),
        "truly best": first_lowest(expected),
        "refitted": again,
        "refitted regret": float(expected[again] - least),
    }
    if folded is not None:
        errors = survey_mean(
            pilot.design, np.column_stack([folded[m] for m in NAMES]), known
        )[0]
        picked = first_lowest(errors)
        result["cross-validation"] = picked
        result["cross-validation regret"] = float(expected[picked] - least)
    return result


def block(task: tuple[str, int]) -> tuple[str, list[dict[str, Any] | None]]:
    """Run one block of one setting."""
    name, part = task
    rng = np.random.default_rng([FIRST_SEED, list(WORLDS).index(name), part])
    return name, [
        one_run(name, rng, part < CROSS_VALIDATED_BLOCKS)
        for _ in range(BLOCK)
    ]


def average(values: list[float]) -> dict[str, float]:
    """Return a simulated average with its 95% interval."""
    mean = float(np.mean(values))
    half = 1.96 * float(np.std(values, ddof=1)) / len(values) ** 0.5
    return {"mean": mean, "low": mean - half, "high": mean + half}


def summary(runs: list[dict[str, Any] | None]) -> dict[str, Any]:
    """Return how often each formula was picked and the cost.

    Runs whose fit failed picked nothing, and stay in the count.
    """
    found = [r for r in runs if r is not None]
    folded = [r for r in found if "cross-validation" in r]
    costly = [r["regret"] for r in found if r["regret"] > 0]
    result: dict[str, Any] = {
        "finished": len(found),
        "failed": len(runs) - len(found),
        "cross_validated_runs": len(folded),
    }
    for key, name in {**WAYS, "truly best": "truly_best"}.items():
        among = folded if key == "cross-validation" else found
        total = len(folded) if key == "cross-validation" else len(runs)
        counts = {
            m: sum(r[key] == i for r in among) for i, m in enumerate(NAMES)
        }
        result[name] = {m: n / total for m, n in counts.items()}
        result[f"{name}_interval"] = {
            m: rate_interval(n, total) for m, n in counts.items()
        }
    return {
        **result,
        "regret": average([r["regret"] for r in found]),
        "regret_with_refitted_cutoffs": average(
            [r["refitted regret"] for r in found]
        ),
        "regret_by_cross_validation": average(
            [r["cross-validation regret"] for r in folded]
        ),
        "picked_another_than_the_best": len(costly),
        "regret_of_those": average(costly),
        "highest_tenth_of_those_starts_at": float(np.quantile(costly, 0.9)),
        "lead_within_one_standard_error": float(
            np.mean([r["close"] for r in found])
        ),
        "lead_within_one_standard_error_interval": rate_interval(
            sum(r["close"] for r in found), len(found)
        ),
    }


def chances(picked: Mapping[str, Floats]) -> dict[str, Floats]:
    """Return how likely each pick is to be right, in three senses.

    ``picked`` holds each setting's share of runs per formula. The first
    chance takes one of the four formulas to be true, each as likely as
    the others. The other two take all eight settings to be equally
    likely, four of them with no formula exactly true.
    """
    table = np.array([picked[t] for t in WORLDS])
    own = np.array([picked[m][i] for i, m in enumerate(NAMES)])
    four = np.array([picked[m] for m in NAMES]).sum(axis=0)
    same_ear = np.array(
        [[WORLDS[t].share == FORMULAS[m][1] for m in NAMES] for t in WORLDS]
    )
    every = table.sum(axis=0)
    with np.errstate(invalid="ignore"):
        return {
            "one of the four is true": own / four,
            "all eight settings": own / every,
            "right ear weight": (table * same_ear).sum(axis=0) / every,
        }


def chances_with_intervals(
    settings: Mapping[str, dict[str, Any]], way: str
) -> dict[str, dict[str, dict[str, float]]]:
    """Add intervals by drawing the simulated counts again."""
    rng = np.random.default_rng(FIRST_SEED)
    folded = way == WAYS["cross-validation"]
    shares = {
        t: np.array([settings[t][way][m] for m in NAMES]) for t in WORLDS
    }
    drawn = []
    for _ in range(REDRAWS):
        again = {}
        for t, share in shares.items():
            total = settings[t]["cross_validated_runs" if folded else "runs"]
            nothing = max(0.0, 1 - share.sum())
            again[t] = rng.multinomial(total, [*share, nothing])[:-1] / total
        drawn.append(chances(again))
    return {
        sense: {
            m: {
                "chance": value[i],
                "low": float(
                    np.nanquantile([d[sense][i] for d in drawn], 0.025)
                ),
                "high": float(
                    np.nanquantile([d[sense][i] for d in drawn], 0.975)
                ),
            }
            for i, m in enumerate(NAMES)
        }
        for sense, value in chances(shares).items()
    }


def main(runs: int) -> tuple[dict[str, Any], dict[str, int]]:
    """Run every setting."""
    collected: dict[str, list[dict[str, Any] | None]] = {
        name: [] for name in WORLDS
    }
    tasks = [(name, part) for part in range(runs // BLOCK) for name in WORLDS]
    with ProcessPoolExecutor(WORKERS) as pool:
        for name, results in pool.map(block, tasks):
            collected[name] += results
    settings = {
        name: {"runs": runs, **summary(found)}
        for name, found in collected.items()
    }
    result = {
        "chance_a_pick_is_right": {
            way: chances_with_intervals(settings, way)
            for way in WAYS.values()
        },
        "runs": runs,
        "first_seed": FIRST_SEED,
        "fold_seed": FOLD_SEED,
        "folds": FOLDS,
        "reference": REFERENCE,
        "settings": settings,
    }
    return result, {
        "requested": runs * len(WORLDS),
        "finished": sum(s["finished"] for s in settings.values()),
        "failed": sum(s["failed"] for s in settings.values()),
    }


if __name__ == "__main__":
    save_runs("formula_recovery", FIRST_SEED, BLOCK, main)
