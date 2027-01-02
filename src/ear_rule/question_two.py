"""Scores a later survey and reads the plan's second decision table.

The trained models come from the pilot. Before scoring, the cutoffs of
each one are refitted on the later survey, in groups of sampling units
that are fixed by the units' own numbers. The refitted models decide,
and every result of the models as trained stands beside them.
"""

from collections.abc import Mapping
from enum import StrEnum
from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from ear_rule.hearing import LOW_FENCE
from ear_rule.ordinal import Design, Floats
from ear_rule.prediction import (
    CHALLENGER,
    CUTOFFS,
    FOLDS,
    NO_HEARING,
    REFERENCE,
    Model,
    calibration,
    chance_above,
    error_of,
    folds_of,
    gains_of,
    limit_of,
    log_scores,
    refit_cutoffs,
    survey_mean,
)

FOLD_SEED = 80_000  # the one grouping the plan names
AGE_GROUPS = {
    "20 to 39": (20, 39),
    "40 to 59": (40, 59),
    "60 to 69": (60, 69),
}
# Differences between the ears in dB, from the first up to the second.
EAR_GAPS = {
    "under 5 dB": (0.0, 5.0),
    "5 to under 15 dB": (5.0, 15.0),
    "15 dB or more": (15.0, np.inf),
}
Flags = NDArray[np.bool_]


class Conclusion(StrEnum):
    """The rows of the second decision table, in the order checked."""

    FAILED = "a check failed, and no replacement is chosen"
    WORSE = "this trained challenger predicts worse than the score"
    BETTER = "the challenger predicts frustration better than the score"
    DESCRIBED = "a gain is described without a claim"
    INCONCLUSIVE = "inconclusive"


def conclude(
    above: bool | None,
    below: bool | None,
    main_passes: bool | None,
    adjusted_passes: bool | None,
) -> Conclusion:
    """Return the first row that applies.

    ``above`` and ``below`` say whether the whole interval of the gain
    lies on that side of zero, and are missing if scoring failed. The
    tests of question 1 are missing if their model failed to fit.
    """
    if above is None or below is None:
        return Conclusion.FAILED
    if below:
        return Conclusion.WORSE
    if above:
        first = main_passes is True and adjusted_passes is True
        return Conclusion.BETTER if first else Conclusion.DESCRIBED
    return Conclusion.INCONCLUSIVE


def fixed_folds(table: pd.DataFrame, seed: int = FOLD_SEED) -> pd.DataFrame:
    """Return a fold for every sampling unit, whatever the row order.

    The units are sorted by stratum and number, then dealt out.
    """
    units = (
        table[["stratum", "unit"]]
        .drop_duplicates()
        .sort_values(["stratum", "unit"])
        .reset_index(drop=True)
    )
    strata = pd.factorize(units["stratum"])[0].astype(np.int64)
    each = Design(np.ones(len(units)), strata, np.arange(len(units)))
    return units.assign(fold=folds_of(each, np.random.default_rng(seed)))


def fold_of_people(
    table: pd.DataFrame, folds: pd.DataFrame
) -> NDArray[np.int64]:
    """Return each person's fold, and refuse a unit without one."""
    found = table[["stratum", "unit"]].merge(
        folds, on=["stratum", "unit"], how="left", validate="many_to_one"
    )["fold"]
    if found.isna().any():
        msg = "A sampling unit of this survey has no stored fold."
        raise ValueError(msg)
    return found.to_numpy(np.int64)


def refitted_chances(  # noqa: PLR0913, PLR0917
    terms: Floats,
    model: Model,
    level: Floats,
    design: Design,
    fold: NDArray[np.int64],
    known: Flags,
) -> Floats:
    """Return predictions with cutoffs fitted to the other folds."""
    link = terms @ model.beta
    found = np.full((len(level), len(CUTOFFS)), np.nan)
    for k in range(FOLDS):
        others, held = known & (fold != k), known & (fold == k)
        cutoffs = refit_cutoffs(
            link[others], level[others], design.weight[others], model.cutoffs
        )
        found[held] = chance_above(terms[held], model.beta, cutoffs)
    return found


def _interval(
    design: Design, difference: Floats, among: Flags
) -> dict[str, float]:
    """Return the average of a difference with its 95% interval."""
    mean, covariance = survey_mean(design, difference[:, None], among)
    half = limit_of(design) * float(covariance[0, 0]) ** 0.5
    return {
        "people": int(among.sum()),
        "gain": float(mean[0]),
        "low": float(mean[0]) - half,
        "high": float(mean[0]) + half,
    }


def compare(
    chances: Mapping[str, Floats],
    level: Floats,
    table: pd.DataFrame,
    design: Design,
    known: Flags,
) -> dict[str, Any]:
    """Return all that the plan reports from one set of predictions."""
    zero = table["worse"].to_numpy(float) <= LOW_FENCE
    score, challenger = chances[REFERENCE], chances[CHALLENGER]
    everyone = np.full(len(level), np.nan)

    def spread(values: Floats) -> Floats:
        wide = everyone.copy()
        wide[known] = values
        return wide

    error = {
        m: spread(error_of(c[known], level[known]))
        for m, c in chances.items()
    }
    gain = error[REFERENCE] - error[CHALLENGER]
    square = (score - (level[:, None] > CUTOFFS)) ** 2 - (
        challenger - (level[:, None] > CUTOFFS)
    ) ** 2
    age = table["age"].to_numpy(float)
    gap = (table["worse"] - table["better"]).to_numpy(float)
    groups = {
        **{
            f"ages {name}": (age >= a) & (age <= b)
            for name, (a, b) in AGE_GROUPS.items()
        },
        **{
            f"ears differ by {name}": (gap >= a) & (gap < b)
            for name, (a, b) in EAR_GAPS.items()
        },
    }
    result: dict[str, Any] = {
        "error_of_the_score": float(
            survey_mean(design, error[REFERENCE][:, None], known)[0][0]
        ),
        "gains": {
            m: _interval(design, error[REFERENCE] - e, known)
            for m, e in error.items()
            if m != REFERENCE
        },
        "from_score_zero": _interval(
            design, np.where(zero, gain, 0.0), known
        ),
        "from_other_scores": _interval(
            design, np.where(zero, 0.0, gain), known
        ),
        "by_cutoff": [
            _interval(design, square[:, cutoff], known) for cutoff in CUTOFFS
        ],
        "log_score": _interval(
            design,
            spread(
                log_scores(score[known], level[known])
                - log_scores(challenger[known], level[known])
            ),
            known,
        ),
        "by_group": {
            name: _interval(design, gain, known & among)
            for name, among in groups.items()
            if (known & among).any()
        },
        "calibration": {
            m: calibration(chances[m], level, design, known)
            for m in (REFERENCE, CHALLENGER)
        },
    }
    if NO_HEARING in error:
        result["share_kept"] = gains_of(error, zero, design, known)["kept"]
    return result


def score_survey(
    table: pd.DataFrame,
    level: Floats,
    trained: Mapping[str, Model],
    columns: Mapping[str, Floats],
    folds: pd.DataFrame,
) -> dict[str, Any]:
    """Score the trained models on a later survey, in both ways.

    The table holds every examined person, and the analysis group with a
    known answer is scored.
    """
    design = Design.from_table(table)
    known = table["included"].to_numpy(bool) & np.isfinite(level)
    fold = fold_of_people(table, folds)
    raw = {
        m: np.where(known[:, None], chance_above(columns[m], *t), np.nan)
        for m, t in trained.items()
    }
    refitted = {
        m: refitted_chances(columns[m], t, level, design, fold, known)
        for m, t in trained.items()
    }
    return {
        "refitted": compare(refitted, level, table, design, known),
        "as_trained": compare(raw, level, table, design, known),
    }
