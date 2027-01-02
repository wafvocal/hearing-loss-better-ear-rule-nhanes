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

from concurrent.futures import ProcessPoolExecutor
from functools import cache
from typing import Any

import numpy as np

from check_prediction_design import (
    FOLDS,
    FORMULAS,
    REFERENCE,
    chance_above,
    cross_validated,
    folds_of,
    losses,
    models,
    stored,
    survey_mean,
)
from ear_rule.ordinal import FitError, Floats, fit_ordinal
from ear_rule.runs import WORKERS
from ear_rule.simulate import UNIT_SPREAD, World, draw, log_odds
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
    nodes, weights = np.polynomial.hermite_e.hermegauss(9)
    chance: Floats = np.zeros_like(odds[1])
    for n, w in zip(nodes, weights / weights.sum(), strict=True):
        chance += w / (1 + np.exp(-(odds[1] + UNIT_SPREAD * n)))
    return np.nan_to_num(odds[0]), odds[1], chance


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
        fits = {
            m: fit_ordinal(terms[m], answers, pilot.design, known)
            for m in NAMES
        }
        folded = (
            cross_validated(answers, folds_of(pilot.design, rng), NAMES)
            if cross_validate
            else None
        )
    except (FitError, np.linalg.LinAlgError):
        return None
    design = groups[0].design
    loss = np.column_stack(
        [
            losses(columns[0][m], f.beta, f.thresholds, later)
            for m, f in fits.items()
        ]
    )
    # Each candidate's expected error above that of the true chances.
    miss = np.column_stack(
        [
            (
                (chance_above(columns[0][m], f.beta, f.thresholds) - chance)
                ** 2
            ).mean(axis=1)
            for m, f in fits.items()
        ]
    )
    expected = survey_mean(design, miss)[0]
    least = float(np.min(expected))
    order = np.argsort(survey_mean(design, loss)[0])
    gap, spread = survey_mean(
        design, (loss[:, order[1]] - loss[:, order[0]])[:, None]
    )
    result = {
        "later survey": int(order[0]),
        "regret": float(expected[order[0]] - least),
        "close": bool(gap[0] < spread[0, 0] ** 0.5),
        "truly best": int(np.argmin(expected)),
    }
    if folded is not None:
        errors = survey_mean(
            pilot.design, np.column_stack([folded[m] for m in NAMES]), known
        )[0]
        picked = int(np.argmin(errors))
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


def summary(runs: list[dict[str, Any] | None]) -> dict[str, Any]:
    """Return how often each formula was picked and the cost."""
    found = [r for r in runs if r is not None]
    folded = [r for r in found if "cross-validation" in r]
    costly = [r["regret"] for r in found if r["regret"] > 0]

    def rates(key: str, among: list[dict[str, Any]]) -> dict[str, float]:
        # Runs whose fit failed picked nothing, and stay in the count.
        every = runs if among is found else among
        return {
            m: float(np.mean([r is not None and r[key] == i for r in every]))
            for i, m in enumerate(NAMES)
        }

    return {
        "finished": len(found),
        "failed": len(runs) - len(found),
        "picked_on_later_survey": rates("later survey", found),
        "truly_best": rates("truly best", found),
        "mean_regret": float(np.mean([r["regret"] for r in found])),
        "picked_another_than_the_best": len(costly),
        "mean_regret_of_those": float(np.mean(costly)),
        "highest_tenth_of_those_starts_at": float(np.quantile(costly, 0.9)),
        "lead_within_one_standard_error": float(
            np.mean([r["close"] for r in found])
        ),
        "cross_validated_runs": len(folded),
        "picked_by_cross_validation": rates("cross-validation", folded),
        "mean_regret_by_cross_validation": float(
            np.mean([r["cross-validation regret"] for r in folded])
        ),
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
    settings = {name: summary(found) for name, found in collected.items()}
    ways = ("picked_on_later_survey", "picked_by_cross_validation")
    result = {
        # If one of the four formulas were true, each as likely as the
        # others beforehand.
        "chance_a_pick_is_right": {
            way: {
                m: settings[m][way][m]
                / sum(settings[t][way][m] for t in NAMES)
                for m in NAMES
            }
            for way in ways
        },
        # If all eight settings were equally likely beforehand, four of
        # them with no formula exactly true.
        "chance_a_pick_is_right_among_all_settings": {
            way: {
                m: settings[m][way][m]
                / sum(settings[t][way][m] for t in WORLDS)
                for m in NAMES
            }
            for way in ways
        },
        "chance_the_pick_has_the_right_ear_weight": {
            way: {
                m: sum(
                    settings[t][way][m]
                    for t in WORLDS
                    if WORLDS[t].share == FORMULAS[m][1]
                )
                / sum(settings[t][way][m] for t in WORLDS)
                for m in NAMES
            }
            for way in ways
        },
        "runs": runs,
        "first_seed": FIRST_SEED,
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
