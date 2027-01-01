"""Reads NHANES files while the confirmation answers stay closed.

The answers that test the hypotheses were published by the CDC years ago, so the only protection
against looking early is a rule the code enforces. Every questionnaire file is read through
:func:`load_questionnaire`, which removes the closed columns before returning the table. They are
returned once ``docs/plan_lock.json`` records the SHA-256 of the final analysis plan and the plan
on disk still matches it.
"""

import hashlib
import json
from pathlib import Path

import pandas as pd

# Hearing questions that test the hypotheses: better-ear items, noise (two wordings), frustration.
CLOSED_COLUMNS = frozenset({"AUQ060", "AUQ070", "AUQ080", "AUQ090", "AUQ100", "AUQ101", "AUQ110"})
# Questionnaire files of the two confirmation surveys: 2015-16 and 2017-March 2020.
CONFIRMATION_FILES = frozenset({"AUQ_I", "P_AUQ"})


class PlanLockError(RuntimeError):
    """Raised when the recorded plan and the plan on disk differ."""


def plan_digest(plan: Path) -> str:
    """Return the SHA-256 of the plan, with line endings normalized across systems."""
    return hashlib.sha256(plan.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def answers_are_open(docs: Path) -> bool:
    """Return True once the final plan is recorded, and raise if it changed afterwards."""
    lock = docs / "plan_lock.json"
    if not lock.exists():
        return False
    recorded = json.loads(lock.read_text(encoding="utf-8"))["plan_sha256"]
    if recorded != plan_digest(docs / "ANALYSIS_PLAN.md"):
        msg = "The analysis plan differs from the version recorded in plan_lock.json."
        raise PlanLockError(msg)
    return True


def load_questionnaire(path: Path, docs: Path) -> pd.DataFrame:
    """Return one questionnaire file, leaving out closed columns while the plan is a draft."""
    table = pd.read_sas(path, format="xport")
    if path.stem.upper() in CONFIRMATION_FILES and not answers_are_open(docs):
        return table.drop(columns=[c for c in table.columns if c in CLOSED_COLUMNS])
    return table
