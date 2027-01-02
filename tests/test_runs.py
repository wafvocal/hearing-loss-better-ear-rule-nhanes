"""A finished run leaves a record; a failed one changes nothing."""

import json
from pathlib import Path

import pytest

from ear_rule import runs
from ear_rule.data_files import file_digest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A project folder whose one survey file matches its checksum."""
    data = tmp_path / "data" / "nhanes"
    data.mkdir(parents=True)
    (data / "ONE.xpt").write_bytes(b"survey")
    entry = {"ONE.xpt": {"sha256": file_digest(data / "ONE.xpt")}}
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "data_files.json").write_text(
        json.dumps({"files": entry})
    )
    return tmp_path


def outcomes(root: Path) -> list[str]:
    lines = (
        (root / "logs" / "runs.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    return [json.loads(line)["outcome"] for line in lines]


def finish(root: Path, value: int, trial: bool = False) -> None:
    with runs.record("demo", root, {"first_seed": 7}, trial) as run:
        run.counts["finished"] = value
        run.save("demo.json", {"value": value})
        run.save("demo.md", "A table")


def test_a_finished_run_saves_its_results_and_a_record(root: Path) -> None:
    finish(root, 1)
    assert json.loads((root / "results" / "demo.json").read_text()) == {
        "value": 1
    }
    assert (root / "results" / "demo.md").read_text() == "A table\n"
    kept = json.loads((root / "results" / "runs" / "demo.json").read_text())
    assert kept["settings"] == {"first_seed": 7}
    assert kept["counts"] == {"finished": 1}
    assert set(kept["packages"]) == set(runs.PACKAGES)
    assert runs.files_without_a_matching_record(root / "results") == []
    assert outcomes(root) == ["started", "finished"]


def fail(root: Path, error: type[BaseException]) -> None:
    with runs.record("demo", root) as run:
        run.save("demo.json", {"value": 2})
        raise error


@pytest.mark.parametrize("error", [RuntimeError, KeyboardInterrupt])
def test_a_failed_run_leaves_earlier_results_in_place(
    root: Path, error: type[BaseException]
) -> None:
    finish(root, 1)
    before = {
        p: p.read_bytes()
        for p in (root / "results").rglob("*")
        if p.is_file()
    }
    with pytest.raises(error):
        fail(root, error)
    assert {
        p: p.read_bytes()
        for p in (root / "results").rglob("*")
        if p.is_file()
    } == before
    assert outcomes(root)[2:] == ["started", f"stopped by {error.__name__}"]


@pytest.mark.parametrize("change", ["edit", "delete"])
def test_changed_data_stops_the_run_before_it_starts(
    root: Path, change: str
) -> None:
    path = root / "data" / "nhanes" / "ONE.xpt"
    if change == "edit":
        path.write_bytes(b"another survey")
    else:
        path.unlink()
    with (
        pytest.raises(runs.ChangedDataError, match=r"ONE\.xpt"),
        runs.record("demo", root),
    ):
        pytest.fail("the block ran on changed data")
    assert not (root / "results").exists()


def test_a_trial_leaves_the_results_alone(root: Path) -> None:
    finish(root, 1)
    finish(root, 2, trial=True)
    assert json.loads((root / "results" / "demo.json").read_text()) == {
        "value": 1
    }
    assert json.loads((root / "trial" / "demo.json").read_text()) == {
        "value": 2
    }


def test_new_results_survive_when_the_old_file_cannot_be_replaced(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    finish(root, 1)

    def refuse(self: Path, target: Path) -> Path:
        raise PermissionError(target)

    monkeypatch.setattr(Path, "replace", refuse)
    with pytest.raises(PermissionError):
        finish(root, 2)
    assert json.loads((root / "results" / "demo.json").read_text()) == {
        "value": 1
    }
    assert json.loads((root / "results" / "demo.json.part").read_text()) == {
        "value": 2
    }
    assert outcomes(root)[-1] == "stopped by PermissionError"


def test_an_edited_results_file_is_noticed(root: Path) -> None:
    finish(root, 1)
    (root / "results" / "demo.json").write_text('{"value": 3}\n')
    (root / "results" / "demo.md").unlink()
    found = runs.files_without_a_matching_record(root / "results")
    assert found == ["demo.json", "demo.md"]


def test_the_code_version_is_known_only_inside_a_repository(
    tmp_path: Path,
) -> None:
    assert runs.code_version(tmp_path) == {
        "commit": None,
        "edited_after_commit": None,
    }
    assert len(str(runs.code_version(ROOT)["commit"])) == 40


def test_stored_results_match_the_runs_that_wrote_them() -> None:
    assert runs.files_without_a_matching_record(ROOT / "results") == []
