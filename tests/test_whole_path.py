"""The path from survey files to a conclusion, on invented files."""

import json
import shutil
from pathlib import Path

import numpy as np
import pyreadstat
import pytest

import reproduce_pilot
from conftest import Project
from ear_rule import runs, starting_level, surveys
from ear_rule.checks import DataCheckError
from ear_rule.data_access import (
    LOCKED,
    ClosedAnswersError,
    manifest_digest,
    plan_digest,
)
from ear_rule.data_files import file_digest
from ear_rule.ear_weight import Group

ALL = (surveys.PILOT, *surveys.CONFIRMATION)
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("survey", ALL, ids=lambda s: s.name)
def test_the_loader_finds_what_the_files_contain(
    project: Project, survey: surveys.Survey
) -> None:
    table = surveys.load_survey(survey, project.data, project.docs)
    truth = project.truth[survey.name]
    assert table["respondent"].tolist() == truth.respondents
    assert table["included"].tolist() == truth.in_group
    kept = np.array(truth.in_group)
    np.testing.assert_allclose(
        table["better"][kept], np.array(truth.better)[kept]
    )
    np.testing.assert_allclose(
        table["worse"][kept], np.array(truth.worse)[kept]
    )
    assert starting_level.scores_zero(table).sum() == truth.score_zero > 100


def test_the_pilot_answers_are_scaled_from_never_to_always(
    project: Project,
) -> None:
    table = surveys.load_survey(
        surveys.PILOT, project.data, project.docs, (surveys.FRUSTRATION,)
    )
    level = surveys.frustration_level(table[surveys.FRUSTRATION])[
        table["included"]
    ]
    truth = project.truth["2011-12"]
    assert level.tolist() == [f for f in truth.frustration if not np.isnan(f)]


@pytest.mark.parametrize("survey", surveys.CONFIRMATION, ids=lambda s: s.name)
def test_the_answers_open_with_the_recorded_plan_and_reach_a_conclusion(
    project: Project, tmp_path: Path, survey: surveys.Survey
) -> None:
    root = Path(shutil.copytree(project.root, tmp_path / "project"))
    data, docs = root / "data" / "nhanes", root / "docs"
    with pytest.raises(ClosedAnswersError):
        surveys.load_survey(survey, data, docs, (surveys.FRUSTRATION,))
    lock = {
        **dict.fromkeys(LOCKED, "kept"),
        "plan_sha256": plan_digest(docs / "ANALYSIS_PLAN.md"),
        "data_files_sha256": manifest_digest(docs),
    }
    (docs / "plan_lock.json").write_text(json.dumps(lock), encoding="utf-8")
    table = surveys.load_survey(survey, data, docs, (surveys.FRUSTRATION,))
    level = surveys.frustration_level(table[surveys.FRUSTRATION]).to_numpy(
        float
    )
    group = Group.prepare(table, survey)
    main = starting_level.hearing_effect(group, level)
    adjusted = starting_level.hearing_effect(group, level, adjusted=True)
    full = starting_level.hearing_effect(
        group, level, extra=surveys.CONFOUNDERS
    )
    # The invented causes are unrelated to frustration, so the third
    # version stays close to the adjusted one.
    assert abs(full.value - adjusted.value) < adjusted.error
    # The files were written with frustration that rises with hearing
    # level alone. Both versions point that way, though the small files,
    # and the few older adults who score zero, may leave a test short.
    assert main.value > 0
    assert adjusted.value > 0
    assert starting_level.conclude(main, adjusted) not in {
        starting_level.Conclusion.FAILED,
        starting_level.Conclusion.OPPOSITE,
        starting_level.Conclusion.LITTLE_EFFECT,
    }


def test_a_repeated_person_stops_a_recorded_run(
    project: Project, tmp_path: Path
) -> None:
    root = Path(shutil.copytree(project.root, tmp_path / "project"))
    path = root / "data" / "nhanes" / "AUX_I.xpt"
    table, _ = pyreadstat.read_xport(str(path))
    table.loc[1, "SEQN"] = table.loc[0, "SEQN"]
    pyreadstat.write_xport(
        table, str(path), file_format_version=5, table_name="INVENTED"
    )
    with pytest.raises(runs.ChangedDataError, match=r"AUX_I\.xpt"):
        load_in_a_run(root)
    entries = {
        p.name: {"sha256": file_digest(p)} for p in path.parent.glob("*.xpt")
    }
    (root / "docs" / "data_files.json").write_text(
        json.dumps({"files": entries})
    )
    with pytest.raises(DataCheckError, match=r"AUX_I\.xpt repeats 1 people"):
        load_in_a_run(root)
    assert not (root / "results").exists()


def load_in_a_run(root: Path) -> None:
    with runs.record("demo", root) as run:
        table = surveys.load_survey(
            surveys.YOUNGER, root / "data" / "nhanes", root / "docs"
        )
        run.save("demo.json", {"people": len(table)})


def assert_same(found: object, stored: object, place: str = "") -> None:
    """Compare nested results, leaving room for the last digits.

    Those digits change with the number of threads.
    """
    if isinstance(stored, dict):
        assert isinstance(found, dict)
        assert found.keys() == stored.keys(), place
        for key, value in stored.items():
            assert_same(found[key], value, f"{place}/{key}")
    elif isinstance(stored, list):
        assert isinstance(found, list)
        assert len(found) == len(stored), place
        for i, value in enumerate(stored):
            assert_same(found[i], value, f"{place}/{i}")
    elif isinstance(stored, float):
        assert found == pytest.approx(stored, rel=1e-8, abs=1e-10), place
    else:
        assert found == stored, place


@pytest.mark.skipif(
    not (ROOT / "data" / "nhanes").exists(),
    reason="the NHANES files are kept locally",
)
def test_the_stored_pilot_figures_are_reproduced() -> None:
    stored = json.loads((ROOT / "results" / "pilot.json").read_text())
    again = json.loads(json.dumps(reproduce_pilot.main()))
    assert_same(again, stored)
