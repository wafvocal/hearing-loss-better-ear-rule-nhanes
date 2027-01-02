"""Runs an analysis and keeps a record of how it was made.

A run starts by comparing the survey files with their recorded
checksums. Results are held in memory and replace the earlier files only
when the whole run has finished. If a file cannot be replaced, the
earlier files are put back. Each finished run leaves a record
beside its results, with the code version, settings, counts and
checksums of the files it wrote. A local log keeps every start, finish
and failure.
"""

import hashlib
import json
import os
import platform
import subprocess
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from ear_rule.data_files import changed_files

# Processes for the simulations: at most four, to leave the computer
# usable, and fewer on a smaller one.
WORKERS = min(4, os.cpu_count() or 1)
# Settings that decide how many threads the numeric libraries use.
THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")

PACKAGES = ("duckdb", "numpy", "pandas", "pyreadstat", "scipy")
# What decides a result, besides the data.
CODE = (
    "src",
    "scripts",
    "sql",
    "pyproject.toml",
    "uv.lock",
)


class ChangedDataError(RuntimeError):
    """Raised when a survey file is missing or has changed."""


@dataclass
class Run:
    """One run in progress, with its counts and the files to write."""

    counts: dict[str, int] = field(default_factory=dict)
    files: dict[str, str] = field(default_factory=dict)

    def save(self, name: str, content: Mapping[str, Any] | str) -> None:
        """Keep a results file, given as text or as values for JSON."""
        if not isinstance(content, str):
            content = json.dumps(
                content, indent=2, default=float, allow_nan=False
            )
        self.files[name] = content.rstrip("\n") + "\n"


def text_digest(text: str) -> str:
    """Return the SHA-256 of a text, whatever its line endings."""
    return hashlib.sha256(text.replace("\r\n", "\n").encode()).hexdigest()


def _git(root: Path, *arguments: str) -> str | None:
    """Return what a git command prints, or None if it fails."""
    found = subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )
    return found.stdout.strip() if found.returncode == 0 else None


def edited_since(root: Path, commit: str) -> bool | None:
    """Return whether the code differs from a commit, if known."""
    changed = _git(root, "diff", "--name-only", commit, "--", *CODE)
    added = _git(
        root, "ls-files", "--others", "--exclude-standard", "--", *CODE
    )
    if changed is None or added is None:
        return None
    return bool(changed or added)


def code_version(root: Path) -> dict[str, Any]:
    """Return the commit of the code and whether it was edited since."""
    commit = _git(root, "rev-parse", "HEAD")
    return {
        "commit": commit,
        "edited_after_commit": edited_since(root, commit) if commit else None,
    }


def package_versions() -> dict[str, str | None]:
    """Return the version of each package, None if it is absent."""
    versions: dict[str, str | None] = {}
    for package in PACKAGES:
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = None
    return versions


def _now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _log(root: Path, entry: Mapping[str, Any]) -> None:
    path = root / "logs" / "runs.jsonl"
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as log:
        log.write(json.dumps(entry) + "\n")


def _write(files: Mapping[Path, str]) -> None:
    """Write every file in full under another name, then swap them in.

    If a swap fails, for example because the old file is open elsewhere,
    every earlier file is put back. The new text stays on disk under a
    name that ends in ``.part``.
    """
    earlier = {p: p.read_bytes() if p.exists() else None for p in files}
    drafts = {path: path.with_name(f"{path.name}.part") for path in files}
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        drafts[path].write_text(text, encoding="utf-8", newline="\n")
    swapped = []
    try:
        for path, draft in drafts.items():
            draft.replace(path)
            swapped.append(path)
    except OSError:
        for path in swapped:
            drafts[path].write_text(
                files[path], encoding="utf-8", newline="\n"
            )
            old = earlier[path]
            if old is None:
                path.unlink()
            else:
                path.write_bytes(old)
        raise


@contextmanager
def record(
    name: str,
    root: Path,
    settings: Mapping[str, Any] | None = None,
    trial: bool = False,
) -> Iterator[Run]:
    """Check the data, run the block and save its results.

    A trial writes to ``trial/`` and leaves ``results/`` alone.
    """
    entry: dict[str, Any] = {
        "run": name,
        "trial": trial,
        "started": _now().isoformat(),
    }
    _log(root, {**entry, "outcome": "started"})
    run = Run()
    try:
        manifest = root / "docs" / "data_files.json"
        changed = changed_files(root / "data" / "nhanes", manifest)
        if changed:
            msg = (
                "These survey files are missing or changed: "
                f"{', '.join(changed)}."
            )
            raise ChangedDataError(msg)
        code, packages = code_version(root), package_versions()
        yield run
        ended = _now()
        run.counts = {name: int(n) for name, n in run.counts.items()}
        if code["edited_after_commit"] is False:
            # The code may have been edited while the run was going on.
            code["edited_after_commit"] = edited_since(root, code["commit"])
        details = {
            **entry,
            "seconds": int(
                (
                    ended - datetime.fromisoformat(entry["started"])
                ).total_seconds()
            ),
            "code": code,
            "python": platform.python_version(),
            "system": platform.platform(),
            "folder": root.resolve().name,
            "workers": WORKERS,
            "threads": {name: os.environ.get(name) for name in THREADS},
            "packages": packages,
            "data_files_sha256": text_digest(
                manifest.read_text(encoding="utf-8")
            ),
            "settings": dict(settings or {}),
            "counts": run.counts,
            "files_sha256": {
                file: text_digest(text) for file, text in run.files.items()
            },
        }
        folder = root / ("trial" if trial else "results")
        files = {folder / file: text for file, text in run.files.items()}
        _write(
            {
                **files,
                folder / "runs" / f"{name}.json": json.dumps(
                    details, indent=2
                )
                + "\n",
            }
        )
    except BaseException as error:
        outcome = f"stopped by {type(error).__name__}"
        _log(
            root,
            {
                **entry,
                "ended": _now().isoformat(),
                "outcome": outcome,
                **{name: int(n) for name, n in run.counts.items()},
            },
        )
        raise
    _log(
        root,
        {
            **entry,
            "ended": ended.isoformat(),
            "outcome": "finished",
            **run.counts,
        },
    )


def files_without_a_matching_record(results: Path) -> list[str]:
    """Return results files that differ from their run's record."""
    wrong = []
    for path in sorted((results / "runs").glob("*.json")):
        recorded = json.loads(path.read_text(encoding="utf-8"))[
            "files_sha256"
        ]
        for file, digest in recorded.items():
            found = results / file
            if (
                not found.exists()
                or text_digest(found.read_text(encoding="utf-8")) != digest
            ):
                wrong.append(file)
    return wrong


def unsuitable_records(results: Path) -> list[str]:
    """Return records of trials and of code that was not committed."""
    return [
        path.stem
        for path in sorted((results / "runs").glob("*.json"))
        for kept in [json.loads(path.read_text(encoding="utf-8"))]
        if kept["trial"]
        or not kept["code"]["commit"]
        or kept["code"]["edited_after_commit"] is not False
    ]


def files_without_a_record(results: Path) -> list[str]:
    """Return results files that no run record mentions."""
    recorded: set[str] = set()
    for path in (results / "runs").glob("*.json"):
        kept = json.loads(path.read_text(encoding="utf-8"))
        recorded |= set(kept["files_sha256"])
    return sorted(
        path.name
        for path in results.iterdir()
        if path.is_file() and path.name not in recorded
    )
