"""Reads NHANES columns and keeps the confirmation answers closed.

The answers that test the hypotheses were published by the CDC years
ago, so the code enforces the rule that keeps them unread. It guards
against mistakes: a person set on looking early could copy the files
and write a lock of their own, and only the public history of the
repository would show it. The package reads every file through
:func:`read_columns`,
which decodes the requested columns and leaves the rest of the file
undecoded. Code with a reader of its own calls
:func:`refuse_closed_answers` first.

A closed column of a confirmation survey is refused until
``docs/plan_lock.json`` records the final analysis plan and the plan on
disk still matches it. The file must also sit in the project's own
``data/nhanes`` folder and match its entry in ``docs/data_files.json``,
whose checksum the lock records as well. Each table then passes the
checks in :mod:`ear_rule.checks` before it is returned.
"""

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

import pandas as pd
import pyreadstat

from ear_rule import checks
from ear_rule.data_files import file_digest

# Hearing questions that test the hypotheses: better-ear items, noise
# (two wordings), frustration.
CLOSED_COLUMNS = frozenset(
    {"AUQ060", "AUQ070", "AUQ080", "AUQ090", "AUQ100", "AUQ101", "AUQ110"}
)
# Respondent numbers of the 2011-12 pilot survey (DEMO_G). Any other
# respondent is treated as confirmation data, so a renamed or copied
# file stays closed as well.
PILOT_RESPONDENTS = (62161, 71916)
# What a lock file must record. The plan and the data manifest are
# compared so far; stage 5 of the build plan adds the models, the code
# and the packages. Until then, a lock that lacks any of them opens
# nothing.
LOCKED = (
    "plan_sha256",
    "models_sha256",
    "code_commit",
    "packages",
    "data_files_sha256",
)


class PlanLockError(RuntimeError):
    """Raised when the lock is incomplete, misplaced or out of date."""


class ClosedAnswersError(PermissionError):
    """Raised when closed answers are requested too early."""


def plan_digest(plan: Path) -> str:
    """Return the SHA-256 of the plan, whatever its line endings."""
    return hashlib.sha256(
        plan.read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()


def manifest_digest(docs: Path) -> str:
    """Return the SHA-256 of the data manifest."""
    return plan_digest(docs / "data_files.json")


def answers_are_open(docs: Path) -> bool:
    """Return True once the plan is recorded; raise if it changed."""
    lock = docs / "plan_lock.json"
    if not lock.exists():
        return False
    recorded = json.loads(lock.read_text(encoding="utf-8"))
    absent = [name for name in LOCKED if not recorded.get(name)]
    if absent:
        msg = f"plan_lock.json lacks {absent}."
        raise PlanLockError(msg)
    if recorded["plan_sha256"] != plan_digest(docs / "ANALYSIS_PLAN.md"):
        msg = (
            "The analysis plan differs from the version recorded in "
            "plan_lock.json."
        )
        raise PlanLockError(msg)
    if recorded["data_files_sha256"] != manifest_digest(docs):
        msg = (
            "The data manifest differs from the version recorded in "
            "plan_lock.json."
        )
        raise PlanLockError(msg)
    return True


def _check_listed(path: Path, docs: Path) -> None:
    """Raise unless the file is the project's own and unchanged."""
    own = docs.resolve().parent / "data" / "nhanes"
    if path.resolve().parent != own:
        msg = f"{path.name} lies outside {own}, so it stays closed."
        raise PlanLockError(msg)
    listed = json.loads((docs / "data_files.json").read_text("utf-8"))
    entry = listed["files"].get(path.name)
    if entry is None or entry["sha256"] != file_digest(path):
        msg = f"{path.name} differs from its entry in data_files.json."
        raise PlanLockError(msg)


def _decode(path: Path, columns: Sequence[str]) -> pd.DataFrame:
    table, _ = pyreadstat.read_xport(str(path), usecols=list(columns))
    missing = [c for c in columns if c not in table.columns]
    if missing:
        msg = f"{path.name} lacks the columns {missing}."
        raise KeyError(msg)
    return pd.DataFrame(table[list(columns)])


def refuse_closed_answers(
    path: Path, columns: Sequence[str], docs: Path
) -> None:
    """Raise an error if the columns hold answers that must stay closed.

    Pilot answers are open wherever the file is kept. Any other file
    must be one of the project's own survey files, unchanged.
    """
    closed = sorted(CLOSED_COLUMNS.intersection(columns))
    if not closed:
        return
    respondents = _decode(path, ["SEQN"])["SEQN"]
    all_pilot = respondents.between(*PILOT_RESPONDENTS).all()
    if all_pilot:
        return
    if not answers_are_open(docs):
        msg = (
            f"{closed} in {path.name} stay closed until the analysis "
            "plan is final."
        )
        raise ClosedAnswersError(msg)
    _check_listed(path, docs)


def read_columns(
    path: Path, columns: Sequence[str], docs: Path
) -> pd.DataFrame:
    """Return the named columns of one file for each respondent."""
    refuse_closed_answers(path, columns, docs)
    table = _decode(path, ["SEQN", *(c for c in columns if c != "SEQN")])
    checks.one_row_per_person(table, path.name)
    checks.allowed_values(table, path.name)
    return table
