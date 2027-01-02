"""Compares 30 scoring formulas on the pilot.

Five starting levels meet six shares for the worse ear. Each formula is
judged by its error on pilot people its model never saw, beside how many
people's scores it changes. The comparison is exploratory. Writes
results/formula_grid.json.
"""

import os

# One thread each, so parallel runs neither compete nor vary.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from typing import Any

import numpy as np

from check_prediction_design import stored
from ear_rule.formulas import (
    AMA,
    GRID,
    LARGE_CHANGE,
    Formula,
    first_lowest,
    formula_terms,
    grouped_errors,
    two_ear_score,
)
from ear_rule.ordinal import Floats
from ear_rule.prediction import NO_HEARING, folds_of, limit_of, survey_mean
from ear_rule.runs import WORKERS, record
from run_simulations import ROOT

# The same 20 groupings as in check_prediction_design.py.
FOLD_SEED, GROUPINGS = 80_000, 20
VERSIONS = {"AMA slope": False, "100 points at the AMA level": True}
RULE = GRID.index(AMA)


def name_of(formula: Formula) -> str:
    """Return a short name, such as "15 dB, share 0.25"."""
    return f"{formula.start:g} dB, share {formula.share:.2f}"


@cache
def prepared(same_end: bool) -> tuple[Any, ...]:
    """Return the pilot with every formula's columns and scores."""
    pilot, level, known, _, _, columns = stored()
    ears = (pilot.table[e].to_numpy(float) for e in ("better", "worse"))
    better, worse = ears
    formulas = [f._replace(same_end=same_end) for f in GRID]
    terms = [
        formula_terms(columns[NO_HEARING], better, worse, f) for f in formulas
    ]
    scores = [two_ear_score(better, worse, f) for f in formulas]
    alone = [two_ear_score(better, better, f) for f in formulas]
    return pilot.design, level, known, terms, scores, alone


def one_grouping(task: tuple[bool, int]) -> tuple[bool, dict[str, Any]]:
    """Return the gains over the AMA formula for one grouping."""
    same_end, split = task
    design, level, known, terms, _, _ = prepared(same_end)
    folds = folds_of(design, np.random.default_rng([FOLD_SEED, split]))
    every, best = grouped_errors(terms, level, design, known, folds)
    errors = np.column_stack([every, best])
    gains = every[:, [RULE]] - errors
    mean, covariance = survey_mean(design, gains, known)
    half = limit_of(design) * np.sqrt(np.diag(covariance))
    return same_end, {
        "gain": mean,
        "low": mean - half,
        "high": mean + half,
        "winner": first_lowest(-mean[:-1]),
    }


def changes(
    scores: list[Floats],
    better_ear: list[Floats],
    among: Any,
    weight: Floats,
) -> Any:
    """Return how each formula changes the scores of the pilot.

    ``better_ear`` holds what each formula would give if the worse ear
    were as good as the better one.
    """

    def share(flag: Any) -> float:
        return float(np.average(flag[among], weights=weight[among]))

    rule = scores[RULE]
    return [
        {
            "moved_by_5_points_or_more": share(
                np.abs(s - rule) >= LARGE_CHANGE - 1e-9
            ),
            "score_zero": share(s <= 0),
            # People whose score the ear weight can change.
            "ears_with_unequal_scores": int(
                (among & (np.abs(s - lone) > 1e-9)).sum()
            ),
            "average_change_in_points": float(
                np.average((s - rule)[among], weights=weight[among])
            ),
        }
        for s, lone in zip(scores, better_ear, strict=True)
    ]


def main() -> None:
    """Compare both versions of the 30 formulas and save the results."""
    tasks = [(v, s) for s in range(GROUPINGS) for v in VERSIONS.values()]
    settings = {"fold_seed": FOLD_SEED, "groupings": GROUPINGS}
    with record("formula_grid", ROOT, settings) as run:
        found: dict[bool, list[dict[str, Any]]] = {False: [], True: []}
        with ProcessPoolExecutor(WORKERS) as pool:
            for end, grouping in pool.map(one_grouping, tasks):
                found[end].append(grouping)
        result: dict[str, Any] = {"groupings": GROUPINGS}
        names = [name_of(f) for f in GRID]
        for label, same_end in VERSIONS.items():
            design, _, known, _, scores, alone = prepared(same_end)
            runs = found[same_end]
            gains = np.array([g["gain"] for g in runs])
            change = changes(scores, alone, known, design.weight)

            def describe(
                i: int, gains: Floats = gains, runs: Any = runs
            ) -> dict[str, Any]:
                return {
                    "average_gain": gains[:, i].mean(),
                    "range": [min(gains[:, i]), max(gains[:, i])],
                    "first_grouping": {
                        k: runs[0][k][i] for k in ("gain", "low", "high")
                    },
                }

            result[label] = {
                "formulas": {
                    name: {
                        "start": GRID[i].start,
                        "worse_ear_share": GRID[i].share,
                        **describe(i),
                        **change[i],
                    }
                    for i, name in enumerate(names)
                },
                "best_in_hindsight": dict(
                    Counter(names[g["winner"]] for g in runs).most_common()
                ),
                "hindsight_gain_of_the_winner": float(
                    gains[:, :-1].max(axis=1).mean()
                ),
                "picked_without_the_people_it_is_judged_on": describe(-1),
            }
        run.counts = {
            "people": int(known.sum()),
            "formulas": len(GRID),
            "groupings_finished": sum(len(g) for g in found.values()),
        }
        run.save("formula_grid.json", result)


if __name__ == "__main__":
    main()
