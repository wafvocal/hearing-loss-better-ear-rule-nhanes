"""Runs every simulated world and writes results/simulations.json."""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from functools import cache
from pathlib import Path

from ear_rule import ear_weight, surveys
from ear_rule.ordinal import Floats
from ear_rule.simulate import EAR_WEIGHT_SHAPES, World, run_world

ROOT = Path(__file__).resolve().parents[1]
DATA, DOCS = ROOT / "data" / "nhanes", ROOT / "docs"
RULE = ear_weight.RULE_SHARE
CURVES = ("straight line", "score curve", "ear curve")
WORLDS = [
    *(World(shape, RULE) for shape in EAR_WEIGHT_SHAPES),
    World("score curve", RULE, by_cutoff=True),
    *(World(shape, RULE, tinnitus=True) for shape in CURVES),
    *(World(shape, share, tinnitus=True) for share in (0.35, 0.5, 0.75) for shape in CURVES),
]
FIRST_SEED = 2027


@cache
def prepare() -> tuple[ear_weight.Group, Floats, list[ear_weight.Group]]:
    """Load the pilot answers and the hearing tests of the confirmation surveys."""
    table = surveys.load_survey(surveys.PILOT, DATA, DOCS, (surveys.FRUSTRATION,))
    level = surveys.frustration_level(table[surveys.FRUSTRATION]).to_numpy(float)
    groups = []
    for survey in surveys.CONFIRMATION:
        full = surveys.load_survey(survey, DATA, DOCS)
        group = ear_weight.Group.prepare(full[full["included"]].reset_index(drop=True), survey)
        if group.design.degrees_of_freedom() != 15 + 10 * (survey is surveys.OLDER):
            raise RuntimeError(survey.name)  # the analysis group must keep the full design
        groups.append(group)
    return ear_weight.Group.prepare(table, surveys.PILOT), level, groups


def block(task: tuple[int, int, int]) -> tuple[int, dict[str, int]]:
    """Run one block of one world."""
    index, part, runs = task
    pilot, level, groups = prepare()
    seed = FIRST_SEED + 1000 * index + part
    return index, run_world(WORLDS[index], pilot, level, groups, runs, seed)


def main(runs: int, size: int = 50) -> None:
    """Share the runs among processes and add up the counts."""
    if runs < size or runs % size:
        msg = f"The number of runs must be a multiple of {size}, so that every run is counted."
        raise ValueError(msg)
    tasks = [(i, part, size) for part in range(runs // size) for i in range(len(WORLDS))]
    totals: list[dict[str, int]] = [{} for _ in WORLDS]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 4)) as pool:
        for index, counts in pool.map(block, tasks):
            for name, value in counts.items():
                totals[index][name] = totals[index].get(name, 0) + value
    worlds = [
        {**asdict(world), "counts": dict(sorted(total.items()))}
        for world, total in zip(WORLDS, totals, strict=True)
    ]
    out = ROOT / "results" / "simulations.json"
    out.parent.mkdir(exist_ok=True)
    text = json.dumps({"runs": runs, "first_seed": FIRST_SEED, "worlds": worlds}, indent=2)
    out.write_text(text + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
