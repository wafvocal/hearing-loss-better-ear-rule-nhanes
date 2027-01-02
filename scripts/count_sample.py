"""Counts the people at each step and saves the counts.

The hearing tests and ages of all three surveys are open. Frustration
answers are counted for the pilot only, because those of the two later
surveys stay closed.
"""

from typing import Any

import numpy as np
import pandas as pd

from ear_rule import hearing, sample, starting_level, surveys
from ear_rule.data_access import read_columns
from ear_rule.hearing import LOW_FENCE, impairment
from ear_rule.runs import record
from run_simulations import DATA, DOCS, ROOT

ALL = (surveys.PILOT, *surveys.CONFIRMATION)
MODEL_INPUTS = (
    *("weight", "stratum", "unit", "age", "male"),
    *("better", "worse", "high_better", "high_worse"),
    *("tinnitus", "infections", "device_or_unknown"),
)
PAGE = """# From the survey files to each analysis

These tables show how many people each step keeps, with the share of the \
step above in parentheses. The frustration answers of the two later surveys \
stay closed until the analysis plan is tagged, so their analysis counts \
are marked as closed.

{tables}

The counts are made by [count_sample.py](../scripts/count_sample.py).
"""


def retests(survey: surveys.Survey, people: pd.Series) -> dict[str, int]:
    """Count the retests that were required and the absent ones."""
    path = DATA / f"{survey.hearing_tests}.xpt"
    table = read_columns(path, hearing.column_names(), DOCS)
    table = table[table["SEQN"].isin(people)]
    asked = absent = 0
    for tone in hearing.AMA_TONES:
        first, again = (
            {
                ear: table[f"{stem}{ear}"]
                .mask(table[f"{stem}{ear}"] == hearing.NOT_OBTAINED_CODE)
                .mask(
                    table[f"{stem}{ear}"] == hearing.NO_RESPONSE_CODE,
                    survey.no_response,
                )
                for ear in "RL"
            }
            for stem in (f"AUXU{tone}", f"AUXR{hearing.RETEST_NAMES[tone]}")
        )
        limit = hearing.RETEST_GAP.get(tone, hearing.DEFAULT_RETEST_GAP)
        for ear, other in ("RL", "LR"):
            called = first[ear] - first[other] >= limit
            asked += int(called.sum())
            absent += int((called & again[ear].isna()).sum())
    return {"retests_called_for": asked, "retests_absent": absent}


def count(survey: surveys.Survey) -> dict[str, int]:
    """Return the counts that need no frustration answer."""
    table = surveys.load_survey(survey, DATA, DOCS)
    kept = table[table["included"]]
    better, worse = kept["better"], kept["worse"]
    return {
        "examined": len(table),
        "due_a_hearing_test": int(table["eligible"].sum()),
        "both_ears_complete": len(kept),
        "score_zero": int((worse <= LOW_FENCE).sum()),
        "ears_with_unequal_scores": int(
            (impairment(better) != impairment(worse)).sum()
        ),
        "possible_cross_hearing": int(
            (kept["missing_retest"] | kept["wide_gap"]).sum()
        ),
        "worse_ear_80_or_more_and_better_under_35": int(
            ((worse >= 80) & (better < 35)).sum()
        ),
        "hearing_device_users": int(kept["device"].sum()),
        "tinnitus_unknown": int(kept["tinnitus"].isna().sum()),
        "high_tones_incomplete": int(kept["high_worse"].isna().sum()),
        "score_zero_lost_to_the_adjusted_version": int(
            (
                kept[["tinnitus", "high_worse"]].isna().any(axis=1)
                & (worse <= LOW_FENCE)
            ).sum()
        ),
        **retests(survey, kept["respondent"]),
    }


def model_inputs(survey: surveys.Survey) -> dict[str, Any]:
    """Return totals of every value the models use, in two groups.

    The second total multiplies each value by the respondent number, so
    it changes when a value is matched to the wrong person.
    """
    answers = (surveys.FRUSTRATION,) if survey is surveys.PILOT else ()
    table = surveys.load_survey(survey, DATA, DOCS, answers)
    values = table[
        [c for c in MODEL_INPUTS if table[c].notna().any()]
    ].astype(float)
    if answers:
        values["frustration"] = surveys.frustration_level(
            table[surveys.FRUSTRATION]
        )
    groups = {
        "both_ears_complete": table["included"],
        "score_zero": starting_level.scores_zero(table),
    }
    return {
        name: {
            column: {
                "total": float(values.loc[kept, column].sum()),
                "total_by_respondent": float(
                    (values[column] * table["respondent"])[kept].sum()
                ),
            }
            for column in values
        }
        for name, kept in groups.items()
    }


def pilot_answers() -> dict[str, int]:
    """Return the pilot counts that use the frustration answer."""
    table = surveys.load_survey(
        surveys.PILOT, DATA, DOCS, (surveys.FRUSTRATION,)
    )
    level = surveys.frustration_level(table[surveys.FRUSTRATION])
    known = table["included"] & level.notna()
    zero = known & (table["worse"] <= LOW_FENCE)
    moved = zero & (table["worse"] > 15)
    unequal = impairment(table["better"].fillna(0)) != impairment(
        table["worse"].fillna(0)
    )
    names = ("never", "seldom", "about half the time", "usually", "always")
    return {
        "answered": int(known.sum()),
        **{
            f"answered: {name}": int((known & (level == i)).sum())
            for i, name in enumerate(names)
        },
        "ears_with_unequal_scores": int((known & unequal).sum()),
        "score_zero": int(zero.sum()),
        "score_zero_ever_frustrated": int((zero & (level >= 1)).sum()),
        "score_zero_half_the_time_or_more": int((zero & (level >= 2)).sum()),
        "score_zero_always": int((zero & (level == 4)).sum()),
        "above_zero_with_a_15_db_start": int(moved.sum()),
        "above_zero_with_a_15_db_start_ever_frustrated": int(
            (moved & (level >= 1)).sum()
        ),
    }


def weighted_shares() -> dict[str, float]:
    """Return the survey-weighted pilot shares quoted in the plan."""
    table = surveys.load_survey(
        surveys.PILOT, DATA, DOCS, (surveys.FRUSTRATION,)
    )
    level = surveys.frustration_level(table[surveys.FRUSTRATION])
    table, level = (
        x[table["included"] & level.notna()] for x in (table, level)
    )
    zero, weight = table["worse"] <= LOW_FENCE, table["weight"]

    def share(flag: pd.Series, among: pd.Series) -> float:
        return float(np.average(flag[among], weights=weight[among]))

    everyone = pd.Series(True, index=table.index)
    return {
        "score_zero": share(zero, everyone),
        "ever_frustrated_if_score_zero": share(level >= 1, zero),
        "ever_frustrated_if_score_positive": share(level >= 1, ~zero),
        "half_the_time_or_more_if_score_zero": share(level >= 2, zero),
        "half_the_time_or_more_if_score_positive": share(level >= 2, ~zero),
        "score_zero_if_ever_frustrated": share(zero, level >= 1),
        "score_zero_if_frustrated_half_the_time_or_more": share(
            zero, level >= 2
        ),
    }


def main() -> dict[str, Any]:
    """Return every count for the surveys and the pilot answers."""
    return {
        "surveys": {s.name: count(s) for s in ALL},
        "steps": {
            s.name: sample.count_steps(
                s, DATA, DOCS, with_answers=s is surveys.PILOT
            )
            for s in ALL
        },
        "model_inputs": {s.name: model_inputs(s) for s in ALL},
        "pilot_answers": pilot_answers(),
        "pilot_weighted_shares": weighted_shares(),
    }


if __name__ == "__main__":
    with record("sample_counts", ROOT) as run:
        counts = main()
        run.counts.update(
            {
                name: found["examined"]
                for name, found in counts["surveys"].items()
            }
        )
        run.save("sample_counts.json", counts)
        run.save(
            "sample_steps.md",
            PAGE.format(tables=sample.steps_table(counts["steps"])),
        )
