"""Both second versions must agree with the package."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from error_measure import ranked_probability_score
from join_check import join_people

from ear_rule import checks, hearing, surveys
from ear_rule.data_access import read_columns

ROOT = Path(__file__).resolve().parents[1]
DATA, DOCS = ROOT / "data" / "nhanes", ROOT / "docs"
sys.path.insert(0, str(ROOT / "scripts"))

from check_prediction_design import losses  # noqa: E402


def test_both_error_measures_give_the_same_scores() -> None:
    rng = np.random.default_rng(1)
    people = 2000
    cutoffs = np.array([1.0, 2.0, 3.0, 4.0])
    term, effect = rng.normal(size=(people, 1)), np.array([1.5])
    answers = rng.integers(0, 5, people).astype(float)
    above = 1 / (1 + np.exp(cutoffs - term * effect))
    edges = np.column_stack([np.ones(people), above, np.zeros(people)])
    probabilities = edges[:, :-1] - edges[:, 1:]
    mine = ranked_probability_score(probabilities, answers)
    package = losses(term, effect, cutoffs, answers)
    np.testing.assert_allclose(mine, package, rtol=0, atol=1e-12)


@pytest.mark.skipif(
    not DATA.exists(), reason="the NHANES files are kept locally"
)
@pytest.mark.parametrize(
    "survey",
    [surveys.PILOT, *surveys.CONFIRMATION],
    ids=lambda survey: survey.name,
)
def test_both_joins_give_the_same_table(survey: surveys.Survey) -> None:
    people = read_columns(
        DATA / f"{survey.demographics}.xpt", ["RIDAGEYR"], DOCS
    )
    tests = read_columns(
        DATA / f"{survey.hearing_tests}.xpt", hearing.column_names(), DOCS
    )
    mine = join_people(people, tests)
    package = checks.add_columns(people, tests, survey.hearing_tests)
    pd.testing.assert_frame_equal(
        mine.reset_index(drop=True), package, check_dtype=False
    )
