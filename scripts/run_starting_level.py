"""Runs the main test on the pilot, then on invented answers for the confirmation surveys.

Writes results/starting_level.json. Each world is run the same number of times, and every run ends
in one conclusion per survey, including a failed fit.
"""

import json
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from typing import Any

import numpy as np
from run_simulations import DATA, RULE, prepare

from ear_rule import ear_weight, starting_level, surveys
from ear_rule.ear_weight import Estimate
from ear_rule.ordinal import Floats, fit_ordinal
from ear_rule.simulate import World, draw, log_odds
from ear_rule.starting_level import hearing_effect, scores_zero

NO_EFFECT = (  # hearing at the formula's tones is unrelated to frustration below 25 dB
    World("score curve", RULE, tinnitus=True),
    World("starts at 35 dB", RULE, tinnitus=True),
    World("score curve", RULE, tinnitus=True, high_tones=True),
)
EFFECT = (
    World("starts at 15 dB", RULE, tinnitus=True),
    World("ear curve", RULE, tinnitus=True),
    World("ear curve", RULE, tinnitus=True, high_tones=True),
    World("ear curve", RULE, tinnitus=True, high_tones=True, by_cutoff=True),
    World("ear curve", RULE, tinnitus=True, high_tones=True, strength=0.5),
    World("ear curve", RULE, tinnitus=True, high_tones=True, strength=0.7),  # as in the pilot
)
WORLDS = (*NO_EFFECT, *EFFECT)
BLOCK, FIRST_SEED = 50, 60_000
BANDS = ((-20, 10), (10, 15), (15, 20), (20, 25))


def block(task: tuple[int, int]) -> tuple[int, list[dict[str, float]]]:
    """Run one block of one world and count what each survey concludes."""
    index, part = task
    pilot, level, groups = prepare()
    rng = np.random.default_rng([FIRST_SEED, index, part])
    counts = []
    for group in groups:
        odds = log_odds(WORLDS[index], pilot, level, group.table)
        count: dict[str, float] = defaultdict(float)
        for _ in range(BLOCK):
            answers = draw(odds, group.design.unit.astype(float), rng)
            found = starting_level.evaluate(group, answers)
            count[found.conclusion.value] += 1
            for name in ("main", "adjusted"):
                estimate: Estimate | None = getattr(found, name)
                count[f"{name} above"] += estimate is not None and estimate.above
                count[f"{name} below"] += estimate is not None and estimate.below
                count[f"{name} fitted"] += estimate is not None
                count[f"{name} total"] += 0.0 if estimate is None else estimate.value
        counts.append(dict(count))
    return index, counts


def describe(estimate: Estimate) -> dict[str, float]:
    """Return an estimate as an odds ratio per 10 dB with its 95% interval."""
    spread = estimate.limit * estimate.error
    low, middle, high = np.exp([estimate.value - spread, estimate.value, estimate.value + spread])
    return {
        "odds_ratio": middle,
        "low": low,
        "high": high,
        "t": estimate.t,
        "t_needed": estimate.limit,
    }


def pilot_result(group: ear_weight.Group, level: Floats) -> dict[str, Any]:
    """Return the pilot estimates and the figures that describe adults with a score of zero."""
    table = group.table
    known = table["included"].to_numpy(bool) & np.isfinite(level)
    zero = scores_zero(table).to_numpy(bool) & known
    weight = table["weight"].to_numpy(float)
    ever, often = level > 0, level > 1

    def share(flag: Floats, among: Floats) -> float:
        return float(np.average(flag[among], weights=weight[among]))

    result: dict[str, Any] = {
        "people_scoring_zero": int(zero.sum()),
        "estimates": {
            "main": describe(hearing_effect(group, level)),
            "adjusted": describe(hearing_effect(group, level, adjusted=True)),
            "main without device users": describe(
                hearing_effect(group, level, drop=("device_or_unknown",))
            ),
        },
        "share_scoring_zero": {
            "all adults": share(zero, known),
            "ever frustrated": share(zero, known & ever),
            "usually or always frustrated": share(zero, known & (level > 2)),
        },
        "ever_frustrated_by_worse_ear_level": {},
    }
    for low, high in BANDS:
        among = (
            zero & table["worse"].gt(low).to_numpy(bool) & table["worse"].le(high).to_numpy(bool)
        )
        result["ever_frustrated_by_worse_ear_level"][f"{low} to {high} dB"] = {
            "people": int(among.sum()),
            "ever": share(ever, among),
            "half the time or more": share(often, among),
        }
    terms = starting_level.main_terms(table, group.survey, adjusted=False)
    result["odds_ratio_by_cutoff"] = [
        describe(
            ear_weight.worse_ear_estimate(
                fit_ordinal(
                    terms,
                    np.where(known, level > cutoff, np.nan).astype(float),
                    group.design,
                    zero,
                ),
                group.design,
            )
        )
        for cutoff in range(4)
    ]
    return result


def main(runs: int) -> None:
    """Run the pilot and the simulations, then save both."""
    if runs < BLOCK or runs % BLOCK:
        msg = f"The number of runs must be a multiple of {BLOCK}, so that every run is counted."
        raise ValueError(msg)
    pilot, level, groups = prepare()
    totals: list[list[dict[str, float]]] = [[defaultdict(float) for _ in groups] for _ in WORLDS]
    tasks = [(i, part) for part in range(runs // BLOCK) for i in range(len(WORLDS))]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 4)) as pool:
        for index, counts in pool.map(block, tasks):
            for total, count in zip(totals[index], counts, strict=True):
                for name, value in count.items():
                    total[name] += value
    simulated = []
    for world, by_survey in zip(WORLDS, totals, strict=True):
        for survey, total in zip(surveys.CONFIRMATION, by_survey, strict=True):
            ended = sum(total.get(c.value, 0) for c in starting_level.Conclusion)
            if ended != runs:
                raise RuntimeError(survey.name)  # every run must end in one conclusion
            typical = {
                name: float(np.exp(total.pop(f"{name} total") / total.pop(f"{name} fitted")))
                for name in ("main", "adjusted")
            }
            counts = {name: int(value) for name, value in sorted(total.items())}
            entry = {"survey": survey.name, **asdict(world), "typical_odds_ratio": typical}
            simulated.append({**entry, "counts": counts})
    result = {
        "pilot": pilot_result(pilot, level),
        "people_scoring_zero": {g.survey.name: int(scores_zero(g.table).sum()) for g in groups},
        "runs": runs,
        "first_seed": FIRST_SEED,
        "simulated": simulated,
    }
    text = json.dumps(result, indent=2, default=float)
    out = DATA.parents[1] / "results" / "starting_level.json"
    out.write_text(text + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
