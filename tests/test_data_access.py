"""The closed answers must stay closed, whatever the file is called."""

import json
from pathlib import Path

import pandas as pd
import pyreadstat
import pytest

from ear_rule import data_access as da

CONFIRMATION_RESPONDENT = 83732.0
PILOT_RESPONDENT = 62161.0


def write_file(path: Path, first: float) -> Path:
    table = pd.DataFrame(
        {
            "SEQN": [first, first + 1],
            "AUQ054": [1.0, 3.0],
            "AUQ110": [5.0, 2.0],
        }
    )
    pyreadstat.write_xport(
        table, str(path), file_format_version=5, table_name="AUQ"
    )
    return path


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    (tmp_path / "ANALYSIS_PLAN.md").write_text(
        "final plan\n", encoding="utf-8"
    )
    return tmp_path


def lock(docs: Path) -> None:
    digest = da.plan_digest(docs / "ANALYSIS_PLAN.md")
    (docs / "plan_lock.json").write_text(
        json.dumps({"plan_sha256": digest}), encoding="utf-8"
    )


@pytest.mark.parametrize("name", ["AUQ_I.xpt", "P_AUQ.xpt", "renamed.xpt"])
def test_closed_answers_are_refused_while_the_plan_is_a_draft(
    docs: Path, name: str
) -> None:
    path = write_file(docs / name, CONFIRMATION_RESPONDENT)
    with pytest.raises(da.ClosedAnswersError, match="AUQ110"):
        da.read_columns(path, ["AUQ054", "AUQ110"], docs)


def test_open_columns_are_returned_alone(docs: Path) -> None:
    path = write_file(docs / "AUQ_I.xpt", CONFIRMATION_RESPONDENT)
    table = da.read_columns(path, ["AUQ054"], docs)
    assert list(table.columns) == ["SEQN", "AUQ054"]
    assert table["AUQ054"].tolist() == [1.0, 3.0]


def test_pilot_answers_are_open(docs: Path) -> None:
    path = write_file(docs / "AUQ_G.xpt", PILOT_RESPONDENT)
    assert da.read_columns(path, ["AUQ110"], docs)["AUQ110"].tolist() == [
        5.0,
        2.0,
    ]


def test_recording_the_final_plan_opens_the_answers(docs: Path) -> None:
    path = write_file(docs / "AUQ_I.xpt", CONFIRMATION_RESPONDENT)
    lock(docs)
    assert da.read_columns(path, ["AUQ110"], docs)["AUQ110"].tolist() == [
        5.0,
        2.0,
    ]


def test_changing_the_plan_after_recording_it_is_refused(docs: Path) -> None:
    path = write_file(docs / "AUQ_I.xpt", CONFIRMATION_RESPONDENT)
    lock(docs)
    (docs / "ANALYSIS_PLAN.md").write_text("another plan\n", encoding="utf-8")
    with pytest.raises(da.PlanLockError):
        da.read_columns(path, ["AUQ110"], docs)


def test_a_missing_column_is_reported(docs: Path) -> None:
    path = write_file(docs / "AUQ_G.xpt", PILOT_RESPONDENT)
    with pytest.raises(KeyError, match="AUQ136"):
        da.read_columns(path, ["AUQ136"], docs)


def test_line_endings_leave_the_plan_digest_unchanged(tmp_path: Path) -> None:
    unix, windows = tmp_path / "a.md", tmp_path / "b.md"
    unix.write_bytes(b"one\ntwo\n")
    windows.write_bytes(b"one\r\ntwo\r\n")
    assert da.plan_digest(unix) == da.plan_digest(windows)


@pytest.mark.parametrize("folder", ["pilot", "scripts", "by_hand"])
def test_no_script_reads_a_whole_later_questionnaire(folder: str) -> None:
    """A script naming a later questionnaire must choose columns."""
    root = Path(__file__).resolve().parents[1]
    for path in (root / folder).glob("*.py"):
        code = path.read_text(encoding="utf-8")
        if "AUQ_I" in code or "P_AUQ" in code:
            assert "usecols" in code or "read_columns" in code, path.name
