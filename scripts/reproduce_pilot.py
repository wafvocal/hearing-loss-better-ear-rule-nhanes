"""Runs the ear-weight tests on the 2011-12 pilot."""

import os

# Several threads change the last digits.
# One thread each, so parallel runs neither compete nor vary.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from pathlib import Path
from typing import Any

import numpy as np

from ear_rule import ear_weight, surveys
from ear_rule.ordinal import Fit, fit_ordinal, jackknife_covariance
from ear_rule.runs import record
from ear_rule.simulate import EAR_WEIGHT_SHAPES, World, model_columns

ROOT = Path(__file__).resolve().parents[1]
VERSIONS: dict[str, dict[str, Any]] = {
    "all respondents": {},
    "without device users": {"drop": ("device_or_unknown",)},
    "adjusted for tinnitus": {"extra": ("tinnitus",)},
    "adjusted for tinnitus and infections": {
        "extra": ("tinnitus", "infections")
    },
    "without possible cross-hearing": {
        "drop": ("missing_retest", "wide_gap")
    },
}
GRID = np.round(np.arange(0.0, 1.0, 0.01), 2)
MOST_INFLUENTIAL = 150  # people with the worst worse ears, each left out once


def main() -> dict[str, Any]:
    """Load the pilot and run every version of the tests."""
    table = surveys.load_survey(
        surveys.PILOT,
        ROOT / "data" / "nhanes",
        ROOT / "docs",
        (surveys.FRUSTRATION,),
    )
    level = surveys.frustration_level(table[surveys.FRUSTRATION]).to_numpy(
        float
    )
    group = ear_weight.Group.prepare(table, surveys.PILOT)
    include = table["included"].to_numpy(bool) & np.isfinite(level)
    design = group.design
    result: dict[str, Any] = {
        "respondents": int(include.sum()),
        "answers_never_to_always": np.bincount(
            level[include].astype(int)
        ).tolist(),
        "t_needed": group.estimate(level).limit,
        "t": {},
        "t_jackknife": {},
        "t_by_cutoff": {},
        "shares_allowed": {},
        "shares_allowed_adjusted_for_tinnitus": {},
    }
    for test in ("score", "shape"):
        terms = ear_weight.model_terms(table, surveys.PILOT, test)
        result["t"][test] = {
            name: group.estimate(level, test, **options).t
            for name, options in VERSIONS.items()
        }
        full = fit_ordinal(terms, level, design, include)
        slow = jackknife_covariance(terms, level, design, include)
        result["t_jackknife"][test] = Fit(
            full.beta, slow, full.deviance, full.thresholds
        ).t()
        result["t_by_cutoff"][test] = [
            fit_ordinal(
                terms,
                np.where(np.isfinite(level), level > cutoff, np.nan),
                design,
                include,
            ).t()
            for cutoff in range(4)
        ]
        kept = ear_weight.shares_kept([group], [level], GRID, test)
        result["shares_allowed"][test] = [min(kept), max(kept)]
        kept = ear_weight.shares_kept(
            [group], [level], GRID, test, ("tinnitus",)
        )
        result["shares_allowed_adjusted_for_tinnitus"][test] = [
            min(kept),
            max(kept),
        ]
    terms = ear_weight.model_terms(table, surveys.PILOT)
    worst = np.argsort(
        np.where(include, -table["worse"].to_numpy(float), np.inf)
    )
    leaving_one_out = []
    for person in worst[:MOST_INFLUENTIAL]:
        others = include.copy()
        others[person] = False
        leaving_one_out.append(fit_ordinal(terms, level, design, others).t())
    result["t_leaving_one_person_out"] = [
        min(leaving_one_out),
        max(leaving_one_out),
    ]
    result["deviance_with_ears_at_5_to_1"] = {
        shape: fit_ordinal(
            model_columns(table, World(shape, ear_weight.RULE_SHARE)),
            level,
            design,
            include,
        ).deviance
        for shape in EAR_WEIGHT_SHAPES
    }
    equal = type(design)(np.ones(len(table)), design.stratum, design.unit)
    result["t_equal_weights"] = fit_ordinal(terms, level, equal, include).t()
    return result


if __name__ == "__main__":
    with record("pilot", ROOT) as run:
        figures = main()
        run.counts["respondents"] = figures["respondents"]
        run.save("pilot.json", figures)
