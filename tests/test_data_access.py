"""The closed answers stay closed until the final plan is recorded."""

import json
from pathlib import Path

import pandas as pd
import pytest

from ear_rule import data_access as da

FIRST_RESPONDENT = {"AUQ_G": 62161.0, "AUQ_I": 83732.0, "P_AUQ": 109263.0, "renamed": 83732.0}


def fake_file(path: Path, **_: str) -> pd.DataFrame:
    first = FIRST_RESPONDENT[path.stem]
    return pd.DataFrame(
        {
            "SEQN": [first, first + 1],
            "AUQ054": [1.0, 3.0],
            "AUQ060": [1.0, 2.0],
            "AUQ110": [5.0, 2.0],
        }
    )


@pytest.fixture
def docs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(da.pd, "read_sas", fake_file)
    (tmp_path / "ANALYSIS_PLAN.md").write_text("final plan\n", encoding="utf-8")
    return tmp_path


def record_plan(docs: Path) -> None:
    digest = da.plan_digest(docs / "ANALYSIS_PLAN.md")
    (docs / "plan_lock.json").write_text(json.dumps({"plan_sha256": digest}), encoding="utf-8")


@pytest.mark.parametrize("name", ["AUQ_I.xpt", "P_AUQ.xpt", "renamed.xpt"])
def test_confirmation_answers_are_removed_while_the_plan_is_a_draft(docs: Path, name: str) -> None:
    assert list(da.load_questionnaire(Path(name), docs)) == ["SEQN", "AUQ054"]


def test_pilot_survey_is_returned_whole(docs: Path) -> None:
    assert "AUQ110" in da.load_questionnaire(Path("AUQ_G.xpt"), docs)


def test_answers_open_once_the_plan_is_recorded(docs: Path) -> None:
    record_plan(docs)
    assert "AUQ110" in da.load_questionnaire(Path("AUQ_I.xpt"), docs)


def test_editing_the_plan_after_recording_it_stops_the_analysis(docs: Path) -> None:
    record_plan(docs)
    (docs / "ANALYSIS_PLAN.md").write_text("changed plan\n", encoding="utf-8")
    with pytest.raises(da.PlanLockError):
        da.load_questionnaire(Path("AUQ_I.xpt"), docs)


def test_digest_is_the_same_on_windows_and_linux(tmp_path: Path) -> None:
    unix, windows = tmp_path / "unix.md", tmp_path / "windows.md"
    unix.write_bytes(b"a\nb\n")
    windows.write_bytes(b"a\r\nb\r\n")
    assert da.plan_digest(unix) == da.plan_digest(windows)
