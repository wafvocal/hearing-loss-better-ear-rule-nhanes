"""The closed answers must stay closed, whatever the file is called."""

import ast
import json
from pathlib import Path

import pandas as pd
import pyreadstat
import pytest

from ear_rule import data_access as da
from ear_rule.data_files import file_digest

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
    """A project with a plan, an empty data folder and no lock."""
    (tmp_path / "data" / "nhanes").mkdir(parents=True)
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "ANALYSIS_PLAN.md").write_text("final plan\n", encoding="utf-8")
    return docs


def here(docs: Path, name: str) -> Path:
    """Return a path in the project's own data folder."""
    return docs.parent / "data" / "nhanes" / name


def lock(docs: Path) -> None:
    """List the data files as they are, then record the plan."""
    files = sorted((docs.parent / "data" / "nhanes").glob("*.xpt"))
    (docs / "data_files.json").write_text(
        json.dumps(
            {"files": {p.name: {"sha256": file_digest(p)} for p in files}}
        ),
        encoding="utf-8",
    )
    recorded = {
        **dict.fromkeys(da.LOCKED, "kept"),
        "plan_sha256": da.plan_digest(docs / "ANALYSIS_PLAN.md"),
        "data_files_sha256": da.manifest_digest(docs),
    }
    (docs / "plan_lock.json").write_text(
        json.dumps(recorded), encoding="utf-8"
    )


@pytest.mark.parametrize("name", ["AUQ_I.xpt", "P_AUQ.xpt", "renamed.xpt"])
def test_closed_answers_are_refused_while_the_plan_is_a_draft(
    docs: Path, name: str
) -> None:
    path = write_file(here(docs, name), CONFIRMATION_RESPONDENT)
    with pytest.raises(da.ClosedAnswersError, match="AUQ110"):
        da.read_columns(path, ["AUQ054", "AUQ110"], docs)


def test_open_columns_are_returned_alone(docs: Path) -> None:
    path = write_file(here(docs, "AUQ_I.xpt"), CONFIRMATION_RESPONDENT)
    table = da.read_columns(path, ["AUQ054"], docs)
    assert list(table.columns) == ["SEQN", "AUQ054"]
    assert table["AUQ054"].tolist() == [1.0, 3.0]


def test_pilot_answers_are_open(docs: Path) -> None:
    path = write_file(here(docs, "AUQ_G.xpt"), PILOT_RESPONDENT)
    assert da.read_columns(path, ["AUQ110"], docs)["AUQ110"].tolist() == [
        5.0,
        2.0,
    ]


def test_recording_the_final_plan_opens_the_answers(docs: Path) -> None:
    path = write_file(here(docs, "AUQ_I.xpt"), CONFIRMATION_RESPONDENT)
    lock(docs)
    assert da.read_columns(path, ["AUQ110"], docs)["AUQ110"].tolist() == [
        5.0,
        2.0,
    ]


def test_changing_the_plan_after_recording_it_is_refused(docs: Path) -> None:
    path = write_file(here(docs, "AUQ_I.xpt"), CONFIRMATION_RESPONDENT)
    lock(docs)
    (docs / "ANALYSIS_PLAN.md").write_text("another plan\n", encoding="utf-8")
    with pytest.raises(da.PlanLockError):
        da.read_columns(path, ["AUQ110"], docs)


def test_a_missing_column_is_reported(docs: Path) -> None:
    path = write_file(here(docs, "AUQ_G.xpt"), PILOT_RESPONDENT)
    with pytest.raises(KeyError, match="AUQ136"):
        da.read_columns(path, ["AUQ136"], docs)


def test_line_endings_leave_the_plan_digest_unchanged(tmp_path: Path) -> None:
    unix, windows = tmp_path / "a.md", tmp_path / "b.md"
    unix.write_bytes(b"one\ntwo\n")
    windows.write_bytes(b"one\r\ntwo\r\n")
    assert da.plan_digest(unix) == da.plan_digest(windows)


# Written out here, so that removing one from the package is noticed.
CLOSED = [f"AUQ{item}" for item in ("060", "070", "080", "090", "100")]
CLOSED += ["AUQ101", "AUQ110"]


def write_answers(
    path: Path, respondents: list[float], column: str, answer: float = 1.0
) -> Path:
    table = pd.DataFrame(
        {"SEQN": respondents, column: [answer] * len(respondents)}
    )
    pyreadstat.write_xport(
        table, str(path), file_format_version=5, table_name="AUQ"
    )
    return path


@pytest.mark.parametrize("column", CLOSED)
def test_every_question_that_tests_the_study_is_closed(
    docs: Path, column: str
) -> None:
    path = write_answers(
        here(docs, "a.xpt"), [CONFIRMATION_RESPONDENT], column
    )
    with pytest.raises(da.ClosedAnswersError, match=column):
        da.read_columns(path, [column], docs)


@pytest.mark.parametrize(
    "respondents",
    [[62160.0], [71917.0], [PILOT_RESPONDENT, CONFIRMATION_RESPONDENT]],
)
def test_one_person_outside_the_pilot_closes_a_file(
    docs: Path, respondents: list[float]
) -> None:
    path = write_answers(here(docs, "a.xpt"), respondents, "AUQ110")
    with pytest.raises(da.ClosedAnswersError):
        da.read_columns(path, ["AUQ110"], docs)


def test_the_first_and_last_pilot_respondents_are_open(docs: Path) -> None:
    path = write_answers(here(docs, "a.xpt"), [62161.0, 71916.0], "AUQ110")
    assert len(da.read_columns(path, ["AUQ110"], docs)) == 2


def test_an_unexpected_answer_stops_the_reading(docs: Path) -> None:
    path = write_answers(
        here(docs, "a.xpt"), [PILOT_RESPONDENT], "AUQ110", 8.0
    )
    with pytest.raises(ValueError, match="AUQ110"):
        da.read_columns(path, ["AUQ110"], docs)


@pytest.mark.parametrize("absent", da.LOCKED)
def test_a_lock_that_leaves_something_out_opens_nothing(
    docs: Path, absent: str
) -> None:
    path = write_file(here(docs, "AUQ_I.xpt"), CONFIRMATION_RESPONDENT)
    lock(docs)
    recorded = json.loads((docs / "plan_lock.json").read_text())
    del recorded[absent]
    (docs / "plan_lock.json").write_text(json.dumps(recorded))
    with pytest.raises(da.PlanLockError, match=absent):
        da.read_columns(path, ["AUQ110"], docs)


def test_a_lock_from_another_folder_opens_nothing(
    docs: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    data = tmp_path_factory.mktemp("project") / "data" / "nhanes"
    data.mkdir(parents=True)
    path = write_file(data / "AUQ_I.xpt", CONFIRMATION_RESPONDENT)
    lock(docs)
    with pytest.raises(da.PlanLockError, match="lies outside"):
        da.read_columns(path, ["AUQ110"], docs)


def test_a_file_missing_from_the_manifest_stays_closed(docs: Path) -> None:
    write_file(here(docs, "AUQ_I.xpt"), CONFIRMATION_RESPONDENT)
    lock(docs)
    copy = write_file(here(docs, "copy.xpt"), CONFIRMATION_RESPONDENT)
    with pytest.raises(da.PlanLockError, match=r"copy\.xpt differs"):
        da.read_columns(copy, ["AUQ110"], docs)


def test_a_changed_file_stays_closed(docs: Path) -> None:
    path = write_file(here(docs, "AUQ_I.xpt"), CONFIRMATION_RESPONDENT)
    lock(docs)
    write_file(path, CONFIRMATION_RESPONDENT + 5)
    with pytest.raises(da.PlanLockError, match="differs from its entry"):
        da.read_columns(path, ["AUQ110"], docs)


def test_a_changed_manifest_opens_nothing(docs: Path) -> None:
    path = write_file(here(docs, "AUQ_I.xpt"), CONFIRMATION_RESPONDENT)
    lock(docs)
    manifest = docs / "data_files.json"
    manifest.write_text(manifest.read_text() + "\n", encoding="utf-8")
    with pytest.raises(da.PlanLockError, match="data manifest differs"):
        da.read_columns(path, ["AUQ110"], docs)


def test_a_lock_with_invented_values_opens_nothing(docs: Path) -> None:
    path = write_file(here(docs, "AUQ_I.xpt"), CONFIRMATION_RESPONDENT)
    lock(docs)
    recorded = json.loads((docs / "plan_lock.json").read_text())
    recorded["data_files_sha256"] = "x"
    (docs / "plan_lock.json").write_text(json.dumps(recorded))
    with pytest.raises(da.PlanLockError, match="data manifest differs"):
        da.read_columns(path, ["AUQ110"], docs)


def texts(node: ast.AST) -> set[str]:
    return {
        part.value
        for part in ast.walk(node)
        if isinstance(part, ast.Constant) and isinstance(part.value, str)
    }


def careless_reads(code: str) -> list[str]:
    """Return calls that name a later questionnaire and read too much.

    A reader that names one of the two files is careless unless it
    limits itself to some columns or to the metadata, and any call that
    names a closed column beside the file is careless too. The guarded
    readers of the package are exempt, because they refuse closed
    columns themselves. File names put together while a script runs
    are beyond this check.
    """
    found = []
    for node in ast.walk(ast.parse(code)):
        if not isinstance(node, ast.Call):
            continue
        named = texts(node)
        if not any("AUQ_I" in t or "P_AUQ" in t for t in named):
            continue
        name = getattr(node.func, "attr", getattr(node.func, "id", ""))
        if name in GUARDED:
            continue
        reader = name in {"R", "open"} or "read" in name
        limited = {k.arg for k in node.keywords} & {"usecols", "metadataonly"}
        if (reader and not limited) or named & set(CLOSED):
            found.append(ast.unparse(node))
    return found


GUARDED = {"read_columns", "refuse_closed_answers", "load_survey"}


def test_no_python_file_reads_later_questionnaires_carelessly() -> None:
    root = Path(__file__).resolve().parents[1]
    paths = [
        path
        for path in root.rglob("*.py")
        if not {".venv", ".git"} & set(path.relative_to(root).parts)
    ]
    assert len(paths) > 40
    for path in paths:
        assert careless_reads(path.read_text(encoding="utf-8")) == [], path


@pytest.mark.parametrize(
    "code",
    [
        "R('AUQ_I')",
        "pd.read_sas('data/nhanes/P_AUQ.xpt')",
        "read_xport('AUQ_I.xpt', usecols=['SEQN', 'AUQ110'])",
        "pyreadstat.read_xport('data/nhanes/AUQ_I.xpt')",
        "pyreadstat.read_xport('data/nhanes/P_AUQ.xpt', 'latin1')",
        "read_file_multiprocessing(read_xport, 'data/nhanes/P_AUQ.xpt')",
        "open('data/nhanes/P_AUQ.xpt', 'rb')",
    ],
)
def test_the_check_notices_a_careless_read(code: str) -> None:
    assert careless_reads(code) != []


@pytest.mark.parametrize(
    "code",
    [
        "read_xport('P_AUQ.xpt', usecols=['SEQN', 'AUQ147'])",
        "read_xport('AUQ_I.xpt', metadataonly=True)",
        "read_columns(data / 'AUQ_I.xpt', ['AUQ146'], docs)",
    ],
)
def test_the_check_allows_a_careful_read(code: str) -> None:
    assert careless_reads(code) == []
