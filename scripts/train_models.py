"""Trains the prediction models on the pilot and stores them.

Writes results/models.json, which the later surveys are scored with, and
results/models_hearing_alone.json, the same models without sex and age.
results/refit_folds.json fixes the groups of sampling units in which
their cutoffs are refitted. results/pilot_calibration.json compares
predicted with reported shares for pilot people the models never saw.
"""

import os

# One thread, because several threads change the last digits.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from pathlib import Path

import numpy as np

from ear_rule import surveys
from ear_rule.ordinal import Design
from ear_rule.prediction import (
    CHALLENGER,
    REFERENCE,
    calibration,
    folds_of,
    held_out_chances,
    models,
    models_as_text,
    train,
)
from ear_rule.question_two import fixed_folds
from ear_rule.runs import record

ROOT = Path(__file__).resolve().parents[1]
DATA, DOCS = ROOT / "data" / "nhanes", ROOT / "docs"
# The same first grouping as in check_prediction_design.py.
FOLD_SEED = (80_000, 0)


def main() -> None:
    """Train, store and check the models."""
    with record("models", ROOT, {"fold_seed": list(FOLD_SEED)}) as run:
        table = surveys.load_survey(
            surveys.PILOT, DATA, DOCS, (surveys.FRUSTRATION,)
        )
        level = surveys.frustration_level(
            table[surveys.FRUSTRATION]
        ).to_numpy(float)
        known = table["included"].to_numpy(bool) & np.isfinite(level)
        design, columns = Design.from_table(table), models(table)
        trained = train(columns, level, design, known)
        folds = folds_of(design, np.random.default_rng(FOLD_SEED))
        chances = held_out_chances(columns, level, design, known, folds)
        alone = train(models(table, background=False), level, design, known)
        run.counts = {
            "people": int(known.sum()),
            "models": len(trained),
            "models_with_hearing_alone": len(alone),
        }
        run.save("models_hearing_alone.json", models_as_text(alone))
        run.save(
            "refit_folds.json",
            {
                survey.name: fixed_folds(
                    surveys.load_survey(survey, DATA, DOCS)
                )
                .astype(int)
                .to_dict("records")
                for survey in surveys.CONFIRMATION
            },
        )
        run.save("models.json", models_as_text(trained))
        run.save(
            "pilot_calibration.json",
            {
                name: calibration(chances[name], level, design, known)
                for name in (REFERENCE, CHALLENGER)
            },
        )


if __name__ == "__main__":
    main()
