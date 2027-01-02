"""Checks the pilot analyses for leakage and for imbalance.

Leakage means that a model learns something it could not know about new
people. Imbalance means that rare answers, small groups or people left
out could tilt a result. The later surveys enter through their hearing
tests and background alone. Writes results/leakage_and_balance.json.
"""

import os

# One thread, because several threads change the last digits.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from dataclasses import replace
from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from ear_rule import surveys
from ear_rule.balance import (
    completeness_weights,
    differences,
    effective_people,
)
from ear_rule.ear_weight import Group
from ear_rule.ordinal import Design, Floats
from ear_rule.prediction import (
    CHALLENGER,
    CUTOFFS,
    FOLDS,
    NO_HEARING,
    NOTHING,
    REFERENCE,
    error_of,
    folds_of,
    held_out_chances,
    limit_of,
    log_scores,
    models,
    survey_mean,
)
from ear_rule.runs import record
from ear_rule.starting_level import hearing_effect, scores_zero
from ear_rule.surveys import CONFOUNDERS
from run_simulations import DATA, DOCS, ROOT

SEED, GROUPINGS, SHUFFLES = 75_000, 20, 20
# The first grouping of check_prediction_design.py.
FOLD_SEED = (80_000, 0)
HEARING = ("better", "worse", "high_better", "high_worse")
BACKGROUND = ("age", "male", "tinnitus", "depression", "device", *CONFOUNDERS)
Flags = NDArray[np.bool_]


def errors(
    columns: dict[str, Floats],
    level: Floats,
    design: Design,
    known: Flags,
    folds: NDArray[np.int64],
) -> dict[str, float]:
    """Return each model's weighted error on people it never saw."""
    chances = held_out_chances(columns, level, design, known, folds)
    return {
        name: float(
            np.average(
                error_of(chance[known], level[known]),
                weights=design.weight[known],
            )
        )
        for name, chance in chances.items()
    }


def leakage(
    group: Group, level: Floats, known: Flags, tables: list[pd.DataFrame]
) -> dict[str, Any]:
    """Look for shared people and for gains that should not exist."""
    rng = np.random.default_rng(SEED)
    design, every = group.design, models(group.table)
    columns = {m: every[m] for m in (NO_HEARING, REFERENCE, CHALLENGER)}
    alone = Design(design.weight, design.stratum, np.arange(len(level)))
    compared = {}
    for name, people in (("whole sampling units", design), ("people", alone)):
        found = []
        for _ in range(GROUPINGS):
            folds = (
                folds_of(design, rng)
                if people is design
                else rng.integers(0, FOLDS, len(level))
            )
            found.append(errors(columns, level, people, known, folds))
        compared[name] = {
            "error_of_the_score": np.mean([e[REFERENCE] for e in found]),
            "challenger_gain": np.mean(
                [e[REFERENCE] - e[CHALLENGER] for e in found]
            ),
        }
    shuffled = []
    for _ in range(SHUFFLES):
        answers = level.copy()
        answers[known] = rng.permutation(level[known])
        e = errors(columns, answers, design, known, folds_of(design, rng))
        shuffled.append([e[NOTHING] - e[m] for m in columns])
    ids = [set(t["respondent"]) for t in tables]
    return {
        "people_in_two_surveys": sum(
            len(a & b) for a, b in combinations(ids, 2)
        ),
        "folds_formed_from": compared,
        "gain_over_no_predictors_with_shuffled_answers": {
            m: {"mean": mean, "highest": top}
            for m, mean, top in zip(
                columns,
                np.mean(shuffled, axis=0),
                np.max(shuffled, axis=0),
                strict=True,
            )
        },
    }


def rare_answers(group: Group, level: Floats, known: Flags) -> dict[str, Any]:
    """Show whether rare strong answers hide a loss or drive a gain."""
    design, columns = group.design, models(group.table)
    folds = folds_of(design, np.random.default_rng(FOLD_SEED))
    chances = held_out_chances(columns, level, design, known, folds)
    fold = folds[design.unit]

    def gain(values: dict[str, Floats]) -> dict[str, float]:
        wide = np.zeros((len(level), 1))
        wide[known, 0] = values[REFERENCE] - values[CHALLENGER]
        mean, covariance = survey_mean(design, wide, known)
        half = limit_of(design) * float(covariance[0, 0]) ** 0.5
        return {
            "gain": mean[0],
            "low": mean[0] - half,
            "high": mean[0] + half,
        }

    pair = (REFERENCE, CHALLENGER)
    by_cutoff = {}
    for cutoff, name in zip(
        CUTOFFS,
        ("ever", "half the time or more", "usually or always", "always"),
        strict=True,
    ):
        square = {
            m: (chances[m][known, cutoff] - (level[known] > cutoff)) ** 2
            for m in pair
        }
        by_cutoff[name] = {
            "share_of_the_score_error": np.average(
                square[REFERENCE], weights=design.weight[known]
            ),
            **gain(square),
        }
    total = sum(c["share_of_the_score_error"] for c in by_cutoff.values())
    for c in by_cutoff.values():
        c["share_of_the_score_error"] /= total
    grouped = {
        "as answered": level,
        "usually and always together": np.minimum(level, 3),
        "half the time or more together": np.minimum(level, 2),
    }
    return {
        "people_by_answer": np.bincount(level[known].astype(int)).tolist(),
        "fewest_always_answers_in_a_fold": int(
            min(
                ((fold == k) & known & (level == 4)).sum()
                for k in range(FOLDS)
            )
        ),
        "share_never": np.average(
            level[known] == 0, weights=design.weight[known]
        ),
        "challenger_gain_by_cutoff": by_cutoff,
        "challenger_gain_in_log_score": gain(
            {m: log_scores(chances[m][known], level[known]) for m in pair}
        ),
        "odds_ratios_with_answers_grouped": {
            name: {
                version: np.exp(
                    hearing_effect(group, answers, adjusted).value
                )
                for version, adjusted in (("main", False), ("adjusted", True))
            }
            for name, answers in grouped.items()
        },
    }


def groups_compared(
    group: Group, level: Floats, tables: list[pd.DataFrame]
) -> dict[str, Any]:
    """Compare the surveys, and the people left out with the rest."""
    kept = [t[t["included"]] for t in tables]
    pilot = tables[0]
    due = pilot["eligible"]
    weight, chance = completeness_weights(pilot, group.design)
    with_depression, rough = completeness_weights(
        pilot, group.design, depression=True
    )

    def corrected(by: Floats) -> dict[str, dict[str, float]]:
        """Return both versions of the main test under other weights."""
        other = replace(group, design=replace(group.design, weight=by))
        found = {}
        for version, adjusted in (("main", False), ("adjusted", True)):
            e = hearing_effect(other, level, adjusted)
            found[version] = {
                "odds_ratio": float(np.exp(e.value)),
                "low": float(np.exp(e.value - e.limit * e.error)),
                "high": float(np.exp(e.value + e.limit * e.error)),
            }
        return found

    complete = (due & pilot["complete"]).to_numpy(bool)
    return {
        "effective_people": {
            s.name: {
                "included": [
                    len(t),
                    effective_people(t["weight"].to_numpy()),
                ],
                "score zero": [
                    int(z.sum()),
                    effective_people(t["weight"][z].to_numpy()),
                ],
            }
            for s, t in zip(
                (surveys.PILOT, *surveys.CONFIRMATION), kept, strict=True
            )
            for z in [scores_zero(t)]
        },
        "gap_from_the_pilot": {
            s.name: differences(kept[0], t, (*BACKGROUND, *HEARING))
            for s, t in zip(surveys.CONFIRMATION, kept[1:], strict=True)
        },
        "gap_of_pilot_people_without_a_complete_test": differences(
            pilot[due & pilot["complete"]],
            pilot[due & ~pilot["complete"]],
            BACKGROUND,
        ),
        "depression_score_unknown": {
            "complete test": pilot.loc[complete, "depression"].isna().mean(),
            "no complete test": pilot.loc[
                due & ~pilot["complete"], "depression"
            ]
            .isna()
            .mean(),
        },
        "largest_weight_factor": {
            "without depression": 1 / np.min(chance[complete]),
            "with depression": 1 / np.min(rough[complete]),
        },
        "odds_ratios_corrected_for_people_left_out": corrected(weight),
        "odds_ratios_corrected_with_depression_as_well": corrected(
            with_depression
        ),
    }


def main() -> None:
    """Run every check and save the results."""
    settings = {
        "seed": SEED,
        "groupings": GROUPINGS,
        "shuffles": SHUFFLES,
        "fold_seed": list(FOLD_SEED),
    }
    with record("leakage_and_balance", ROOT, settings) as run:
        pilot = surveys.load_survey(
            surveys.PILOT, DATA, DOCS, (surveys.FRUSTRATION,)
        )
        tables = [
            pilot,
            *(
                surveys.load_survey(s, DATA, DOCS)
                for s in surveys.CONFIRMATION
            ),
        ]
        level = surveys.frustration_level(
            pilot[surveys.FRUSTRATION]
        ).to_numpy(float)
        known = pilot["included"].to_numpy(bool) & np.isfinite(level)
        group = Group.prepare(pilot, surveys.PILOT)
        run.counts = {"people": int(known.sum())}
        run.save(
            "leakage_and_balance.json",
            {
                "leakage": leakage(group, level, known, tables),
                "rare_answers": rare_answers(group, level, known),
                "groups": groups_compared(group, level, tables),
            },
        )


if __name__ == "__main__":
    main()
