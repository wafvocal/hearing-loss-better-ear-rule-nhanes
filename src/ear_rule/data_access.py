"""Reads NHANES columns and keeps the confirmation answers closed.

The answers that test the hypotheses were published by the CDC years
ago, so the only protection against looking early is a rule the code
enforces. The package reads every file through :func:`read_columns`,
which decodes the requested columns and leaves the rest of the file
undecoded. Code with a reader of its own calls
:func:`refuse_closed_answers` first.

A closed column of a confirmation survey is refused until
``docs/plan_lock.json`` records the final analysis plan and the plan on
disk still matches it. Each table then passes the checks in
:mod:`ear_rule.checks` before it is returned.
"""

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

import pandas as pd
import pyreadstat

from ear_rule import checks

# Hearing questions that test the hypotheses: better-ear items, noise
# (two wordings), frustration.
CLOSED_COLUMNS = frozenset(
    {"AUQ060", "AUQ070", "AUQ080", "AUQ090", "AUQ100", "AUQ101", "AUQ110"}
)
# Respondent numbers of the 2011-12 pilot survey (DEMO_G). Any other
# respondent is treated as confirmation data, so a renamed or copied
# file stays closed as well.
PILOT_RESPONDENTS = (62161, 71916)
# What a lock file must record. Only the plan is compared so far; stage
# 5 of the build plan adds the other comparisons. Until then, a lock
# that holds the plan alone opens nothing.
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
    return True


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

    A survey file kept in a project's ``data/nhanes`` folder answers to
    the ``docs`` folder of that project and to no other.
    """
    closed = sorted(CLOSED_COLUMNS.intersection(columns))
    if not closed:
        return
    respondents = _decode(path, ["SEQN"])["SEQN"]
    all_pilot = respondents.between(*PILOT_RESPONDENTS).all()
    if all_pilot:
        return
    folder = path.resolve().parent
    if folder.parts[-2:] == ("data", "nhanes"):
        own = folder.parents[1] / "docs"
        if docs.resolve() != own:
            msg = f"{path.name} answers to the lock in {own}."
            raise PlanLockError(msg)
    if not answers_are_open(docs):
        msg = (
            f"{closed} in {path.name} stay closed until the analysis "
            "plan is final."
        )
        raise ClosedAnswersError(msg)


def read_columns(
    path: Path, columns: Sequence[str], docs: Path
) -> pd.DataFrame:
    """Return the named columns of one file for each respondent."""
    refuse_closed_answers(path, columns, docs)
    table = _decode(path, ["SEQN", *(c for c in columns if c != "SEQN")])
    checks.one_row_per_person(table, path.name)
    checks.allowed_values(table, path.name)
    return table
