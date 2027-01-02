"""Survey tables are built correctly from small invented files."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat
import pytest

from ear_rule import hearing, surveys
from ear_rule.checks import DataCheckError
from ear_rule.data_access import ClosedAnswersError

FIRST = 62161.0


def save(table: pd.DataFrame, path: Path) -> None:
    pyreadstat.write_xport(
        table, str(path), file_format_version=5, table_name="T"
    )


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """Five people, of whom two belong in the analysis group.

    One is aged 15, one has an untested ear and one was never examined.
    """
    ids = FIRST + np.arange(5)
    demo = pd.DataFrame(
        {
            "SEQN": ids,
            "WTMEC2YR": [1.0, 2.0, 3.0, 4.0, 0.0],
            "SDMVSTRA": [90.0, 90.0, 91.0, 91.0, 91.0],
            "SDMVPSU": [1.0, 2.0, 1.0, 2.0, 2.0],
            "RIDAGEYR": [30.0, 69.0, 15.0, 40.0, 50.0],
            "RIAGENDR": [1.0, 2.0, 1.0, 2.0, 1.0],
            "SIAPROXY": [2.0, 2.0, 2.0, 2.0, np.nan],
            "RIDRETH3": [3.0, 4.0, 1.0, 6.0, 3.0],
            "DMDEDUC2": [5.0, 4.0, np.nan, 9.0, 2.0],
            "SIALANG": [1.0, 2.0, 1.0, 1.0, 1.0],
        }
    )
    questions = pd.DataFrame(
        {
            "SEQN": ids,
            "AUQ146": [2.0, 1.0, np.nan, 2.0, 2.0],
            "AUQ191": [1.0, 2.0, np.nan, 9.0, 2.0],
            "AUQ136": [2.0, 1.0, np.nan, 2.0, 2.0],
            "AUQ110": [5.0, 1.0, np.nan, 9.0, 5.0],
            "AUQ054": [1.0, 2.0, np.nan, 3.0, 1.0],
            "AUQ300": [1.0, 2.0, np.nan, 9.0, 2.0],
            "AUQ330": [3.0, 1.0, np.nan, 2.0, 2.0],
            "AUQ370": [2.0, 1.0, np.nan, 7.0, 2.0],
        }
    )
    tests = pd.DataFrame(
        {c: np.full(5, np.nan) for c in hearing.column_names()}
    )
    for tone in hearing.RETEST_NAMES:
        tests[f"AUXU{tone}R"] = [10.0, 60.0, 10.0, 20.0, 10.0]
        tests[f"AUXU{tone}L"] = [20.0, 30.0, 10.0, 888.0, 10.0]
    tests.insert(0, "SEQN", ids)
    mood = pd.DataFrame({"SEQN": ids})
    for i in range(1, 10):
        mood[f"DPQ0{i}0"] = [1.0, 3.0, np.nan, 2.0, 0.0]
    mood["DPQ090"] = [0.0, 3.0, np.nan, 7.0, 0.0]
    save(mood, tmp_path / "DPQ_G.xpt")
    save(demo, tmp_path / "DEMO_G.xpt")
    save(questions, tmp_path / "AUQ_G.xpt")
    # The fifth person was never examined.
    save(tests[:4], tmp_path / "AUX_G.xpt")
    return tmp_path


def test_examined_people_stay_and_the_group_is_marked(folder: Path) -> None:
    table = surveys.load_survey(surveys.PILOT, folder, folder)
    assert len(table) == 4  # the person with zero weight was never examined
    assert table["eligible"].tolist() == [True, True, False, True]
    assert table["included"].tolist() == [True, True, False, False]


def test_better_and_worse_ear_are_sorted(folder: Path) -> None:
    table = surveys.load_survey(surveys.PILOT, folder, folder)
    assert table["better"].tolist()[:2] == [10.0, 30.0]
    assert table["worse"].tolist()[:2] == [20.0, 60.0]
    assert table["device"].tolist()[:2] == [False, True]


def test_unknown_answers_stay_unknown(folder: Path) -> None:
    table = surveys.load_survey(surveys.PILOT, folder, folder)
    assert table["tinnitus"].tolist()[:2] == [1.0, 0.0]
    assert table["tinnitus"][2:].isna().all()
    assert table["device"].tolist() == [False, True, False, False]
    assert table["device_or_unknown"].tolist() == [False, True, True, False]


def test_swapping_the_ears_changes_nothing(folder: Path) -> None:
    before = surveys.load_survey(surveys.PILOT, folder, folder)
    tests, _ = pyreadstat.read_xport(str(folder / "AUX_G.xpt"))
    swap = {
        c: c[:-1] + ("L" if c.endswith("R") else "R")
        for c in hearing.column_names()
    }
    save(tests.rename(columns=swap), folder / "AUX_G.xpt")
    pd.testing.assert_frame_equal(
        before, surveys.load_survey(surveys.PILOT, folder, folder)
    )


def test_surveys_that_skip_infections_leave_them_missing(
    folder: Path,
) -> None:
    survey = replace(surveys.PILOT, asked_infections=False)
    assert (
        surveys.load_survey(survey, folder, folder)["infections"].isna().all()
    )


def test_outcomes_pass_the_plan_lock(folder: Path) -> None:
    table = surveys.load_survey(surveys.PILOT, folder, folder, ("AUQ110",))
    assert table["AUQ110"].tolist()[:2] == [5.0, 1.0]
    questions, _ = pyreadstat.read_xport(str(folder / "AUQ_G.xpt"))
    save(
        questions.assign(SEQN=questions["SEQN"] + 50000), folder / "AUQ_G.xpt"
    )
    with pytest.raises(ClosedAnswersError):
        surveys.load_survey(surveys.PILOT, folder, folder, ("AUQ110",))


def test_answers_given_by_someone_else_leave_the_group(folder: Path) -> None:
    people, _ = pyreadstat.read_xport(str(folder / "DEMO_G.xpt"))
    save(
        people.assign(SIAPROXY=[1.0, 2.0, 2.0, 2.0, 2.0]),
        folder / "DEMO_G.xpt",
    )
    table = surveys.load_survey(surveys.PILOT, folder, folder)
    assert table["complete"].tolist() == [True, True, False, False]
    assert table["included"].tolist() == [False, True, False, False]
    assert table["proxy"].tolist() == [True, False, False, False]


def test_measured_causes_are_coded_with_gaps_for_unknowns(
    folder: Path,
) -> None:
    table = surveys.load_survey(surveys.PILOT, folder, folder)

    def column(name: str) -> list[float]:
        return table[name].fillna(-1).tolist()

    assert column("firearms") == [1, 0, -1, -1]
    assert column("job_noise") == [0, 1, -1, 0]
    assert column("noise_outside_work") == [0, 1, -1, -1]
    assert column("non_hispanic_black") == [0, 1, 0, 0]
    assert column("mexican_american") == [0, 0, 1, 0]
    assert column("college_graduate") == [1, 0, -1, -1]
    assert column("some_college") == [0, 1, -1, -1]
    assert column("spanish_interview") == [0, 1, 0, 0]
    # One refused item leaves the whole score unknown.
    assert column("depression") == [8, 27, -1, -1]


def test_frustration_runs_from_never_to_always() -> None:
    level = surveys.frustration_level(
        pd.Series([5.0, 3.0, 1.0, 7.0, 9.0, np.nan])
    )
    assert level.tolist()[:3] == [0.0, 2.0, 4.0]
    assert level[3:].isna().all()


@pytest.mark.parametrize("name", ["DEMO_G", "AUQ_G", "AUX_G", "DPQ_G"])
def test_a_repeated_person_in_any_file_stops_the_load(
    folder: Path, name: str
) -> None:
    table, _ = pyreadstat.read_xport(str(folder / f"{name}.xpt"))
    save(
        pd.concat([table, table[:1]], ignore_index=True),
        folder / f"{name}.xpt",
    )
    with pytest.raises(DataCheckError, match=f"{name}.xpt repeats 1 people"):
        surveys.load_survey(surveys.PILOT, folder, folder)


def test_a_test_result_for_an_unexamined_person_stops_the_load(
    folder: Path,
) -> None:
    demo, _ = pyreadstat.read_xport(str(folder / "DEMO_G.xpt"))
    save(demo.assign(WTMEC2YR=0.0), folder / "DEMO_G.xpt")
    with pytest.raises(DataCheckError, match="never examined"):
        surveys.load_survey(surveys.PILOT, folder, folder)
