"""Runs an analysis and keeps a record of how it was made.

A run starts by comparing the survey files with their recorded
checksums. Results are held in memory and replace the earlier files only
when the whole run has finished. Each finished run leaves a record
beside its results, with the code version, settings, counts and
checksums of the files it wrote. A local log keeps every start, finish
and failure.
"""

import hashlib
import json
import platform
import subprocess
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

from ear_rule.data_files import changed_files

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
            content = json.dumps(content, indent=2, default=float)
        self.files[name] = content.rstrip("\n") + "\n"


def text_digest(text: str) -> str:
    """Return the SHA-256 of a text, whatever its line endings."""
    return hashlib.sha256(text.replace("\r\n", "\n").encode()).hexdigest()


def code_version(root: Path) -> dict[str, Any]:
    """Return the commit of the code and whether it was edited since."""

    def git(*arguments: str) -> str | None:
        found = subprocess.run(
            ["git", "-C", str(root), *arguments],
            capture_output=True,
            text=True,
            check=False,
        )
        return found.stdout.strip() if found.returncode == 0 else None

    commit = git("rev-parse", "HEAD")
    changes = git("status", "--porcelain", "--", *CODE) if commit else None
    return {
        "commit": commit,
        "edited_after_commit": bool(changes) if commit else None,
    }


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
    the new text stays on disk under a name that ends in ``.part``.
    """
    drafts = {path: path.with_name(f"{path.name}.part") for path in files}
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        drafts[path].write_text(text, encoding="utf-8", newline="\n")
    for path, draft in drafts.items():
        draft.replace(path)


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
        code = code_version(root)
        yield run
        ended = _now()
        details = {
            **entry,
            "seconds": int(
                (
                    ended - datetime.fromisoformat(entry["started"])
                ).total_seconds()
            ),
            "code": code,
            "python": platform.python_version(),
            "packages": {package: version(package) for package in PACKAGES},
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
                **run.counts,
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
