"""The second decision table, and the scoring that feeds it."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ear_rule import prediction as p
from ear_rule import question_two as q
from ear_rule import surveys
from ear_rule.ordinal import Design, Floats
from test_ear_weight import answers, group

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("above", "below", "main", "adjusted", "row"),
    [
        (None, None, True, True, q.Conclusion.FAILED),
        (False, True, True, True, q.Conclusion.WORSE),
        (True, False, True, True, q.Conclusion.BETTER),
        (True, False, True, False, q.Conclusion.DESCRIBED),
        (True, False, False, True, q.Conclusion.DESCRIBED),
        (True, False, True, None, q.Conclusion.DESCRIBED),
        (True, False, None, None, q.Conclusion.DESCRIBED),
        (False, False, True, True, q.Conclusion.INCONCLUSIVE),
    ],
)
def test_the_first_row_that_applies_is_the_conclusion(
    above: bool | None,
    below: bool | None,
    main: bool | None,
    adjusted: bool | None,
    row: q.Conclusion,
) -> None:
    assert q.conclude(above, below, main, adjusted) is row


@pytest.fixture(scope="module")
def survey() -> tuple[pd.DataFrame, Floats, dict[str, p.Model]]:
    """A later survey with some people outside the group or unknown."""
    early, late = group(11, people=3000), group(12, people=3000)
    trained = p.train(
        p.models(early.table),
        answers(early, 0.5, 1),
        early.design,
        np.ones(3000, dtype=bool),
    )
    level = answers(late, 0.5, 2)
    level[::40] = np.nan
    # Ages are whole years, as in NHANES.
    table = late.table.assign(age=late.table["age"].clip(20, 69).round())
    return table, level, trained


def scored(table: pd.DataFrame, level: Floats, trained: dict) -> dict:
    folds = q.fixed_folds(table)
    return q.score_survey(table, level, trained, p.models(table), folds)


def test_the_folds_and_the_result_ignore_the_row_order(
    survey: tuple[pd.DataFrame, Floats, dict[str, p.Model]],
) -> None:
    table, level, trained = survey
    order = np.random.default_rng(1).permutation(len(table))
    mixed = table.iloc[order].reset_index(drop=True)
    pd.testing.assert_frame_equal(q.fixed_folds(table), q.fixed_folds(mixed))
    part = table[table["included"]].reset_index(drop=True)
    pd.testing.assert_frame_equal(q.fixed_folds(table), q.fixed_folds(part))
    first = scored(table, level, trained)["refitted"]["gains"]
    second = scored(mixed, level[order], trained)["refitted"]["gains"]
    for name, gain in first.items():
        assert second[name] == pytest.approx(gain, abs=1e-10)


def test_every_stratum_is_split_between_folds() -> None:
    table = pd.DataFrame(
        {"stratum": np.repeat(np.arange(119, 134), 2), "unit": [1, 2] * 15}
    )
    folds = q.fixed_folds(table)
    assert folds.groupby("stratum")["fold"].nunique().eq(2).all()
    assert folds["fold"].value_counts().eq(6).all()


def test_a_unit_without_a_fold_is_refused() -> None:
    table = pd.DataFrame({"stratum": [1.0, 1.0], "unit": [1.0, 2.0]})
    with pytest.raises(ValueError, match="no stored fold"):
        q.fold_of_people(table, q.fixed_folds(table).iloc[:1])


def test_the_parts_of_the_result_fit_together(
    survey: tuple[pd.DataFrame, Floats, dict[str, p.Model]],
) -> None:
    table, level, trained = survey
    for found in scored(table, level, trained).values():
        gain = found["gains"][p.CHALLENGER]
        known = table["included"] & np.isfinite(level)
        assert gain["people"] == known.sum()
        assert gain["low"] < gain["gain"] < gain["high"]
        parts = found["from_score_zero"], found["from_other_scores"]
        assert sum(x["gain"] for x in parts) == pytest.approx(gain["gain"])
        cutoffs = [c["gain"] for c in found["by_cutoff"]]
        assert np.mean(cutoffs) == pytest.approx(gain["gain"])
        for start in ("ages", "ears"):
            groups = [
                g for n, g in found["by_group"].items() if n.startswith(start)
            ]
            assert sum(g["people"] for g in groups) == known.sum()


def test_refitting_scores_nobody_with_their_own_answer(
    survey: tuple[pd.DataFrame, Floats, dict[str, p.Model]],
) -> None:
    table, level, trained = survey
    design = Design.from_table(table)
    fold = q.fold_of_people(table, q.fixed_folds(table))
    known = table["included"].to_numpy(bool) & np.isfinite(level)
    terms, model = p.models(table)[p.CHALLENGER], trained[p.CHALLENGER]
    changed = np.where(fold == 3, 4 - level, level)
    first, second = (
        q.refitted_chances(terms, model, y, design, fold, known)
        for y in (level, changed)
    )
    held = known & (fold == 3)
    np.testing.assert_array_equal(first[held], second[held])
    assert np.isnan(first[~known]).all()
    # The result equals the errors used in the simulations.
    part = np.flatnonzero(known)
    inside = Design(
        design.weight[part], design.stratum[part], design.unit[part]
    )
    np.testing.assert_allclose(
        p.error_of(first[part], level[part]),
        p.recalibrated(terms[part], model, level[part], inside, fold[part]),
        atol=1e-9,
    )


@pytest.mark.skipif(
    not (ROOT / "data" / "nhanes").exists(),
    reason="the NHANES files are kept locally",
)
def test_the_stored_folds_are_the_ones_the_rule_gives() -> None:
    stored = json.loads((ROOT / "results" / "refit_folds.json").read_text())
    for survey in surveys.CONFIRMATION:
        table = surveys.load_survey(
            survey, ROOT / "data" / "nhanes", ROOT / "docs"
        )
        found = q.fixed_folds(table).astype(int).to_dict("records")
        assert found == stored[survey.name]
