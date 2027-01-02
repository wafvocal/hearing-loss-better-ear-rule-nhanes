"""Simulates the earlier ear-weight test, for results/simulations.json.

These simulations showed that the data cannot settle the ear weight,
which is why the plan now reports a range of shares.
"""

import os

# One thread each, so parallel runs neither compete nor vary.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from functools import cache
from pathlib import Path
from typing import Any

from ear_rule import ear_weight, surveys
from ear_rule.ordinal import Floats
from ear_rule.runs import WORKERS, record
from ear_rule.simulate import EAR_WEIGHT_SHAPES, World, run_world

ROOT = Path(__file__).resolve().parents[1]
DATA, DOCS = ROOT / "data" / "nhanes", ROOT / "docs"
RULE = ear_weight.RULE_SHARE
CURVES = ("straight line", "score curve", "ear curve")
WORLDS = [
    *(World(shape, RULE) for shape in EAR_WEIGHT_SHAPES),
    World("score curve", RULE, by_cutoff=True),
    *(World(shape, RULE, tinnitus=True) for shape in CURVES),
    *(
        World(shape, share, tinnitus=True)
        for share in (0.35, 0.5, 0.75)
        for shape in CURVES
    ),
]
FIRST_SEED = 2027
BLOCK = 50
# Runs per setting behind every quoted figure. Fewer runs are a trial.
FULL = 1000


@cache
def prepare() -> tuple[ear_weight.Group, Floats, list[ear_weight.Group]]:
    """Load the pilot answers and the later surveys' hearing tests."""
    table = surveys.load_survey(
        surveys.PILOT, DATA, DOCS, (surveys.FRUSTRATION,)
    )
    level = surveys.frustration_level(table[surveys.FRUSTRATION]).to_numpy(
        float
    )
    groups = []
    for survey in surveys.CONFIRMATION:
        full = surveys.load_survey(survey, DATA, DOCS)
        group = ear_weight.Group.prepare(
            full[full["included"]].reset_index(drop=True), survey
        )
        if group.design.degrees_of_freedom() != 15 + 10 * (
            survey is surveys.OLDER
        ):
            msg = f"The {survey.name} group lost part of the survey design."
            raise RuntimeError(msg)
        groups.append(group)
    return ear_weight.Group.prepare(table, surveys.PILOT), level, groups


def block(task: tuple[int, int, int]) -> tuple[int, dict[str, int]]:
    """Run one block of one world."""
    index, part, runs = task
    pilot, level, groups = prepare()
    seed = (FIRST_SEED, index, part)
    return index, run_world(WORLDS[index], pilot, level, groups, runs, seed)


def save_runs(
    name: str,
    first_seed: int,
    size: int,
    simulate: Callable[[int], tuple[dict[str, Any], dict[str, int]]],
) -> None:
    """Run the simulations asked for, then save them with a record.

    The number of runs comes from the command line.

    ``simulate`` returns the results, and how many runs were requested,
    finished and failed.
    """
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else FULL
    if runs < size or runs % size:
        msg = (
            f"The number of runs must be a multiple of {size}, so that "
            "every run is counted."
        )
        raise ValueError(msg)
    settings = {"runs": runs, "first_seed": first_seed}
    with record(name, ROOT, settings, trial=runs < FULL) as run:
        result, run.counts = simulate(runs)
        if (
            run.counts["requested"]
            != run.counts["finished"] + run.counts["failed"]
        ):
            raise RuntimeError(run.counts)
        run.save(f"{name}.json", result)


def main(runs: int) -> tuple[dict[str, Any], dict[str, int]]:
    """Share the runs among processes and add up the counts."""
    tasks = [
        (i, part, BLOCK)
        for part in range(runs // BLOCK)
        for i in range(len(WORLDS))
    ]
    totals: list[dict[str, int]] = [{} for _ in WORLDS]
    with ProcessPoolExecutor(WORKERS) as pool:
        for index, counts in pool.map(block, tasks):
            for name, value in counts.items():
                totals[index][name] = totals[index].get(name, 0) + value
    worlds = [
        {**asdict(world), "counts": dict(sorted(total.items()))}
        for world, total in zip(WORLDS, totals, strict=True)
    ]
    ended = [
        sum(total.get(c.value, 0) for c in ear_weight.Conclusion)
        for total in totals
    ]
    counts = {
        "requested": runs * len(WORLDS),
        "finished": sum(ended),
        # A failed fit stops the whole script, so none is ever counted.
        "failed": 0,
    }
    return {"runs": runs, "first_seed": FIRST_SEED, "worlds": worlds}, counts


if __name__ == "__main__":
    save_runs("simulations", FIRST_SEED, BLOCK, main)
