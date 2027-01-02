"""The steps must count the right people and respect the lock."""

import json
from pathlib import Path

import pytest

import count_sample
from conftest import Project
from ear_rule import sample, surveys
from ear_rule.data_access import ClosedAnswersError

RESULTS = Path(__file__).resolve().parents[1] / "results"


def test_the_pilot_steps_match_the_invented_files(project: Project) -> None:
    found = sample.count_steps(
        surveys.PILOT, project.data, project.docs, with_answers=True
    )
    truth = project.truth["2011-12"]
    assert found["examined"] == len(truth.respondents)
    assert found["tested"] == truth.tested < (found["in_age_range"] or 0)
    assert found["own_answers"] == found["question_2"] == sum(truth.in_group)
    assert found["both_ears_complete"] > found["own_answers"]
    assert found["score_zero"] == found["question_1"] == truth.score_zero
    steps = [found[key] or 0 for key in sample.STEPS]
    assert steps == sorted(steps, reverse=True)
    assert 0 < (found["question_1_adjusted"] or 0) < truth.score_zero


def test_analysis_counts_stay_closed_for_the_later_surveys(
    project: Project,
) -> None:
    with pytest.raises(ClosedAnswersError):
        sample.count_steps(
            surveys.YOUNGER, project.data, project.docs, with_answers=True
        )
    found = sample.count_steps(
        surveys.YOUNGER, project.data, project.docs, with_answers=False
    )
    assert [found[key] for key in sample.ANALYSES] == [None, None, None]


def test_the_table_shows_shares_and_marks_closed_counts() -> None:
    open_survey = dict.fromkeys(sample.STEPS, 1000) | {
        "score_zero": 250,
        "question_1": 249,
    }
    closed = dict.fromkeys(sample.STEPS, 2000)
    nothing: dict[str, int | None] = dict.fromkeys(sample.ANALYSES)
    text = sample.steps_table(
        {"A": {**nothing, **open_survey}, "B": {**nothing, **closed}}
    )
    assert (
        "People with a score above zero | 250 (25%) | 2,000 (100%) |" in text
    )
    assert "| 249 | closed |" in text


def test_a_step_without_a_count_is_refused() -> None:
    with pytest.raises(ValueError, match="in_survey_file has no count for A"):
        sample.steps_table({"A": dict.fromkeys(sample.STEPS)})


@pytest.mark.skipif(
    not count_sample.DATA.exists(), reason="the NHANES files are kept locally"
)
def test_the_real_counts_equal_the_stored_ones() -> None:
    stored = json.loads(
        (RESULTS / "sample_counts.json").read_text(encoding="utf-8")
    )
    assert json.loads(json.dumps(count_sample.main())) == stored
