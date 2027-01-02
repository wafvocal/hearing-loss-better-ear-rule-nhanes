"""The SQL count must agree when all is well and expose an error."""

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyreadstat
import pytest

import audit_counts
import count_sample
from conftest import Project
from ear_rule import hearing, sample, starting_level, surveys
from ear_rule.data_access import ClosedAnswersError

RESULTS = Path(__file__).resolve().parents[1] / "results"


@pytest.fixture(autouse=True)
def invented_data(project: Project, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(count_sample, "DATA", project.data)
    monkeypatch.setattr(count_sample, "DOCS", project.docs)


def disputed(data: Path, docs: Path) -> set[str]:
    """Return the names of the figures on which the versions differ."""
    python = audit_counts.flatten(count_sample.main())
    sql = audit_counts.count_in_sql(data, docs)
    lines = audit_counts.differences(python, sql)
    return {line.split(":")[0].split("/")[-1] for line in lines}


def test_both_versions_agree_on_the_invented_surveys(
    project: Project, tmp_path: Path
) -> None:
    stored = tmp_path / "sample_counts.json"
    stored.write_text(json.dumps(count_sample.main()), encoding="utf-8")
    found = audit_counts.audit(stored, project.data, project.docs)
    assert found["figures_that_agree"] == 296
    assert found["figures_still_closed"] == 6


def test_a_changed_level_in_a_copy_is_caught(
    project: Project, tmp_path: Path
) -> None:
    copy = tmp_path / "nhanes"
    shutil.copytree(project.data, copy)
    path = copy / "AUX_G.xpt"
    table, _ = pyreadstat.read_xport(str(path))
    levels = table[hearing.column_names(hearing.AMA_TONES)[:8]]
    perfect = levels.max(axis=1).le(10) & levels.notna().all(axis=1)
    person = table.index[perfect][0]
    table.loc[person, ["AUXU500R", "AUXU500L"]] = 110.0
    pyreadstat.write_xport(
        table, str(path), file_format_version=5, table_name="INVENTED"
    )
    assert "score_zero" in disputed(copy, project.docs)


ORIGINAL_THRESHOLDS = hearing.thresholds


def without_retests(
    readings: pd.DataFrame, no_response: hearing.Levels
) -> pd.DataFrame:
    """Return the levels as they would be if retests were forgotten."""
    blank = readings.copy()
    blank[[c for c in blank if c.startswith("AUXR")]] = np.nan
    return ORIGINAL_THRESHOLDS(blank, no_response)


@pytest.mark.parametrize(
    ("change", "figure"),
    [
        ((hearing, "thresholds", without_retests), "score_zero"),
        ((hearing, "NOT_OBTAINED_CODE", 889), "both_ears_complete"),
        ((hearing, "CROSS_HEARING_GAP", 30.0), "possible_cross_hearing"),
        ((hearing, "RETEST_GAP", {}), "retests_called_for"),
        ((starting_level, "LOW_FENCE", 30.0), "question_1"),
        ((surveys, "VALID_FREQUENCY", (1, 4)), "answered"),
        ((sample, "scores_zero", lambda t: t["worse"] <= 25), "score_zero"),
    ],
)
def test_an_error_in_the_package_is_caught(
    project: Project,
    monkeypatch: pytest.MonkeyPatch,
    change: tuple[object, str, object],
    figure: str,
) -> None:
    monkeypatch.setattr(*change)
    assert figure in disputed(project.data, project.docs)


@pytest.mark.parametrize(
    ("column", "spoil"),
    [
        ("male", lambda t: 1 - t["male"]),
        ("stratum", lambda t: t["unit"]),
        ("tinnitus", lambda t: t["tinnitus"].shift(1)),
        ("high_worse", lambda t: t["high_better"]),
        ("weight", lambda t: t["weight"].sample(frac=1, random_state=1)),
        ("device_or_unknown", lambda t: t["device_or_unknown"] & False),
    ],
)
def test_an_error_in_a_model_value_is_caught(
    project: Project,
    monkeypatch: pytest.MonkeyPatch,
    column: str,
    spoil: Callable[[pd.DataFrame], pd.Series],
) -> None:
    original = surveys.load_survey

    def spoiled(*arguments: Any) -> pd.DataFrame:
        table = original(*arguments)
        return table.assign(**{column: spoil(table).to_numpy()})

    monkeypatch.setattr(surveys, "load_survey", spoiled)
    assert "total_by_respondent" in disputed(project.data, project.docs)


def test_a_gap_read_as_zero_is_caught(
    project: Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = surveys.load_survey

    def spoiled(*arguments: Any) -> pd.DataFrame:
        table = original(*arguments)
        assert table["tinnitus"].isna().any()
        return table.assign(tinnitus=table["tinnitus"].fillna(0))

    monkeypatch.setattr(surveys, "load_survey", spoiled)
    found = disputed(project.data, project.docs)
    # Only the count of known values can tell the two apart.
    assert "known" in found
    assert "total" not in found


def test_a_difference_stops_the_audit(
    project: Project, tmp_path: Path
) -> None:
    counts = count_sample.main()
    counts["steps"]["2011-12"]["tested"] += 1
    counts["pilot_weighted_shares"]["score_zero"] += 1e-9
    del counts["pilot_answers"]["answered"]
    stored = tmp_path / "sample_counts.json"
    stored.write_text(json.dumps(counts), encoding="utf-8")
    with pytest.raises(audit_counts.CountsDisagreeError) as caught:
        audit_counts.audit(stored, project.data, project.docs)
    lines = str(caught.value).splitlines()
    assert len(lines) == 3
    assert lines[0].startswith("pilot_answers/answered: absent in Python")


def test_closed_answers_stay_closed_in_sql(
    project: Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened = {
        name: source._replace(frustration="AUQ110")
        for name, source in audit_counts.SOURCES.items()
    }
    monkeypatch.setattr(audit_counts, "SOURCES", opened)
    with pytest.raises(ClosedAnswersError):
        audit_counts.count_in_sql(project.data, project.docs)


REAL = audit_counts.DATA


@pytest.mark.skipif(
    not REAL.exists(), reason="the NHANES files are kept locally"
)
def test_the_real_counts_agree_with_the_stored_ones() -> None:
    found = audit_counts.audit(
        RESULTS / "sample_counts.json", REAL, audit_counts.DOCS
    )
    assert found["figures_that_agree"] == 296


@pytest.mark.parametrize("name", ["AUQ_I.xpt", "P_AUQ.xpt"])
def test_a_later_questionnaire_is_never_read_whole(
    project: Project, name: str
) -> None:
    with pytest.raises(ClosedAnswersError):
        audit_counts.read_whole(project.data / name, project.docs)
