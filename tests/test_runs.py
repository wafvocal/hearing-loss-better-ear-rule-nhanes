"""A finished run leaves a record; a failed one changes nothing."""

import json
import platform
import subprocess
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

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


def finish(root: Path, value: float, trial: bool = False) -> None:
    with runs.record("demo", root, {"first_seed": 7}, trial) as run:
        run.counts["finished"] = 1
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


def test_a_failed_swap_puts_the_earlier_files_back(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    finish(root, 1)
    original = Path.replace

    def refuse_the_table(self: Path, target: Path) -> Path:
        if target.name == "demo.md":
            raise PermissionError(target)
        return original(self, target)

    monkeypatch.setattr(Path, "replace", refuse_the_table)
    with pytest.raises(PermissionError):
        finish(root, 2)
    monkeypatch.undo()
    results = root / "results"
    assert json.loads((results / "demo.json").read_text()) == {"value": 1}
    assert json.loads((results / "demo.json.part").read_text()) == {
        "value": 2
    }
    assert runs.files_without_a_matching_record(results) == []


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


def git(root: Path, *arguments: str) -> None:
    who = ["-c", "user.name=test", "-c", "user.email=test@example.org"]
    subprocess.run(
        ["git", "-C", str(root), *who, *arguments],
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repository(root: Path) -> Path:
    """The same project folder with its code committed."""
    for folder in ("src", "scripts", "sql"):
        (root / folder).mkdir()
        (root / folder / "code.txt").write_text("one\n")
    for file in ("pyproject.toml", "uv.lock"):
        (root / file).write_text("one\n")
    git(root, "init", "-q")
    git(root, "add", "src", "scripts", "sql", "pyproject.toml", "uv.lock")
    git(root, "commit", "-q", "--no-verify", "-m", "code")
    return root


def kept_record(root: Path, folder: str = "results") -> dict[str, Any]:
    path = root / folder / "runs" / "demo.json"
    found: dict[str, Any] = json.loads(path.read_text())
    return found


def test_a_record_describes_the_run(
    repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = iter([1_000, 1_042])
    monkeypatch.setattr(
        runs, "_now", lambda: datetime.fromtimestamp(next(clock), UTC)
    )
    finish(repository, 1)
    kept = kept_record(repository)
    manifest = repository / "docs" / "data_files.json"
    assert kept["trial"] is False
    assert kept["seconds"] == 42
    assert len(kept["code"]["commit"]) == 40
    assert kept["code"]["edited_after_commit"] is False
    assert kept["python"] == platform.python_version()
    assert kept["packages"]["numpy"] == version("numpy")
    assert kept["data_files_sha256"] == runs.text_digest(manifest.read_text())
    assert runs.unsuitable_records(repository / "results") == []


@pytest.mark.parametrize("folder", ["src", "scripts", "sql"])
@pytest.mark.parametrize("new", [True, False])
def test_edited_code_is_recorded(
    repository: Path, folder: str, new: bool
) -> None:
    name = "new.txt" if new else "code.txt"
    (repository / folder / name).write_text("two\n")
    finish(repository, 1)
    assert kept_record(repository)["code"]["edited_after_commit"] is True
    assert runs.unsuitable_records(repository / "results") == ["demo"]


def test_an_edit_during_the_run_is_recorded(repository: Path) -> None:
    with runs.record("demo", repository) as run:
        (repository / "src" / "code.txt").write_text("two\n")
        run.save("demo.json", {"value": 1})
    assert kept_record(repository)["code"]["edited_after_commit"] is True


def test_a_git_failure_leaves_the_edit_status_unknown(
    repository: Path,
) -> None:
    (repository / ".git" / "index").write_bytes(b"damaged")
    found = runs.code_version(repository)
    assert found["commit"]
    assert found["edited_after_commit"] is None


def test_a_trial_says_so_and_is_unsuitable(repository: Path) -> None:
    finish(repository, 1, trial=True)
    assert kept_record(repository, "trial")["trial"] is True
    assert runs.unsuitable_records(repository / "trial") == ["demo"]


def test_an_absent_package_leaves_the_results_intact(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def find(package: str) -> str:
        if package == "duckdb":
            raise PackageNotFoundError(package)
        return "1.0"

    monkeypatch.setattr(runs, "version", find)
    finish(root, 1)
    assert kept_record(root)["packages"]["duckdb"] is None


def test_a_missing_number_is_refused(root: Path) -> None:
    with pytest.raises(ValueError, match="JSON"):
        finish(root, float("nan"))


def test_a_results_file_without_a_record_is_noticed(root: Path) -> None:
    finish(root, 1)
    (root / "results" / "stray.json").write_text("{}")
    assert runs.files_without_a_record(root / "results") == ["stray.json"]


def test_stored_results_come_from_committed_code() -> None:
    """Four files were kept from drafts made before records existed."""
    assert runs.unsuitable_records(ROOT / "results") == []
    assert runs.files_without_a_record(ROOT / "results") == [
        "prediction_design_draft_0.5.json",
        "simulations_draft_0.2_table.json",
        "simulations_draft_0.3_table.json",
        "starting_level_first_check.json",
    ]


def test_stored_results_match_the_runs_that_wrote_them() -> None:
    assert runs.files_without_a_matching_record(ROOT / "results") == []
