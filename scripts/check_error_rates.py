"""Counts false alarms of every version of the main test.

Nothing about hearing raises frustration in these invented answers, so
each version should pass in 2.5% of the runs in either direction. Writes
results/error_rates.json.
"""

import os

# One thread each, so parallel runs neither compete nor vary.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np

from ear_rule import surveys
from ear_rule.ordinal import FitError
from ear_rule.runs import WORKERS
from ear_rule.simulate import World, draw, log_odds
from ear_rule.starting_level import hearing_effect
from ear_rule.surveys import CONFOUNDERS
from run_simulations import RULE, prepare, save_runs

NO_LINK = World("score curve", RULE, strength=0.0)
# Whether each version is adjusted, and the columns it adds to that.
VERSIONS: dict[str, tuple[bool, tuple[str, ...]]] = {
    "main": (False, ()),
    "adjusted": (True, ()),
    "fully adjusted": (True, CONFOUNDERS),
    "fully adjusted, with depression": (True, (*CONFOUNDERS, "depression")),
}
BLOCK, FIRST_SEED = 50, 70_000


def block(task: tuple[int, int]) -> tuple[int, Counter[str]]:
    """Run one block on one later survey."""
    survey, part = task
    pilot, level, groups = prepare()
    group = groups[survey]
    rng = np.random.default_rng([FIRST_SEED, survey, part])
    odds = log_odds(NO_LINK, pilot, level, group.table)
    count: Counter[str] = Counter()
    for _ in range(BLOCK):
        answers = draw(odds, group.design.unit.astype(float), rng)
        for name, (adjusted, extra) in VERSIONS.items():
            try:
                found = hearing_effect(group, answers, adjusted, extra=extra)
            except (FitError, np.linalg.LinAlgError):
                count[f"{name}/failed to fit"] += 1
                continue
            count[f"{name}/above"] += found.above
            count[f"{name}/below"] += found.below
    return survey, count


def main(runs: int) -> tuple[dict[str, Any], dict[str, int]]:
    """Run both later surveys and turn the counts into rates."""
    totals = [Counter[str]() for _ in surveys.CONFIRMATION]
    tasks = [(s, p) for p in range(runs // BLOCK) for s in range(len(totals))]
    with ProcessPoolExecutor(WORKERS) as pool:
        for survey, count in pool.map(block, tasks):
            totals[survey] += count
    rates = {
        survey.name: {
            name: {
                outcome: total[f"{name}/{outcome}"] / runs
                for outcome in ("above", "below", "failed to fit")
            }
            for name in VERSIONS
        }
        for survey, total in zip(surveys.CONFIRMATION, totals, strict=True)
    }
    requested = runs * len(totals)
    # Failed fits are a stored outcome, so every run finishes.
    return {"runs": runs, "first_seed": FIRST_SEED, "rates": rates}, {
        "requested": requested,
        "finished": requested,
        "failed": 0,
    }


if __name__ == "__main__":
    save_runs("error_rates", FIRST_SEED, BLOCK, main)
