"""Asks whether frustration begins below the 25 dB where the formula starts counting.

Writes results/starting_level.json with the pilot result and, for invented answers, how often the
confirmation surveys would detect such an effect. Each setting is run 400 times.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from run_simulations import RULE, prepare

from ear_rule import ear_weight, surveys
from ear_rule.ordinal import Floats, fit_ordinal
from ear_rule.simulate import World, draw, log_odds
from ear_rule.surveys import Survey

LOW, FENCE = 10.0, 25.0
SHAPES = ("straight line", "score curve", "starts at 35 dB", "starts at 15 dB", "ear curve")
WORLDS = [World(shape, share, tinnitus=True) for share in (RULE, 0.5) for shape in SHAPES]
BLOCK, BLOCKS, FIRST_SEED = 25, 16, 40_000


def terms_with_low_start(table: pd.DataFrame, survey: Survey, extra: tuple[str, ...]) -> Floats:
    """Return the score test's terms plus the two ears' hearing loss from 10 to 25 dB."""
    low = sum((table[ear].clip(LOW, FENCE) - LOW) / 10 for ear in ("better", "worse"))
    return np.column_stack([ear_weight.model_terms(table, survey, extra=extra), low])


def estimate(
    group: ear_weight.Group, level: Floats, extra: tuple[str, ...]
) -> ear_weight.Estimate:
    """Return the effect of hearing loss between 10 and 25 dB."""
    include = group.table["included"].to_numpy(bool)
    for name in extra:
        include = include & group.table[name].notna().to_numpy(bool)
    x = terms_with_low_start(group.table, group.survey, extra)
    return ear_weight.worse_ear_estimate(
        fit_ordinal(x, level, group.design, include), group.design
    )


def block(task: tuple[int, int]) -> tuple[int, list[bool]]:
    """Run one block of one world."""
    index, part = task
    pilot, level, groups = prepare()
    rng = np.random.default_rng(FIRST_SEED + 100 * index + part)
    odds = [log_odds(WORLDS[index], pilot, level, g.table) for g in groups]
    passes = []
    for _ in range(BLOCK):
        found = [
            estimate(g, draw(o, g.design.unit.astype(float), rng), ("tinnitus",))
            for g, o in zip(groups, odds, strict=True)
        ]
        passes.append(ear_weight.pool(found).above)
    return index, passes


def main() -> None:
    """Run the pilot and the simulations, then save both."""
    pilot, level, _ = prepare()
    result: dict[str, Any] = {"pilot": {}, "runs": BLOCK * BLOCKS, "simulated": []}
    for name, extra in {"unadjusted": (), "adjusted for tinnitus": ("tinnitus",)}.items():
        found = estimate(pilot, level, extra)
        result["pilot"][name] = {"t": found.t, "t_needed": found.limit, "value": found.value}
    passes: list[list[bool]] = [[] for _ in WORLDS]
    with ProcessPoolExecutor(8) as pool:
        for index, part in pool.map(
            block, [(i, p) for p in range(BLOCKS) for i in range(len(WORLDS))]
        ):
            passes[index] += part
    for world, flags in zip(WORLDS, passes, strict=True):
        result["simulated"].append(
            {"shape": world.shape, "share": world.share, "passes": float(np.mean(flags))}
        )
    text = json.dumps(result, indent=2, default=float)
    out = Path(surveys.__file__).parents[2] / "results" / "starting_level.json"
    out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
