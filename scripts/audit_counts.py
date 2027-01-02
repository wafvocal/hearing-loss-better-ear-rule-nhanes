"""Counts the sample again in SQL and compares the two versions.

The SQL version reads the demographics and hearing files with pandas,
where the package uses pyreadstat, and its settings are typed again from
the analysis plan. The questionnaires pass through the package's lock,
so the closed frustration answers stay closed here as well.
"""

import json
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from ear_rule.data_access import read_columns
from ear_rule.runs import record
from run_simulations import DATA, DOCS, ROOT

QUERIES = ROOT / "sql" / "count_audit.sql"
# The files, weight and device question of each survey. Only the pilot's
# frustration answers are open.
SOURCES = {
    "2011-12": ("DEMO_G", "AUQ_G", "AUX_G", "WTMEC2YR", "AUQ146", "AUQ110"),
    "2015-16": ("DEMO_I", "AUQ_I", "AUX_I", "WTMEC2YR", "AUQ146", None),
    "2017-20": ("P_DEMO", "P_AUQ", "P_AUX", "WTMECPRP", "AUQ147", None),
}
# First readings and retests at 0.5 to 8 kHz. The second reading at 1
# kHz has the code 1K2 and stays out.
READINGS = "AUX(U(500|1K1|[23468]K)|R(5C|1K1|[23468]K))[RL]"
TABLES = """
CREATE TABLE person (
    survey TEXT, id INTEGER, status INTEGER, weight DOUBLE, age INTEGER
);
CREATE TABLE answer (
    survey TEXT, id INTEGER, device INTEGER, tinnitus INTEGER,
    frustration INTEGER
);
CREATE TABLE listed (survey TEXT, id INTEGER);
CREATE TABLE reading (survey TEXT, id INTEGER, name TEXT, code INTEGER);
"""
# Largest difference allowed between two weighted shares.
TOLERANCE = 1e-12

Figures = dict[str, float | None]


class CountsDisagreeError(RuntimeError):
    """Raised when the SQL counts differ from the stored ones."""


def fill(db: duckdb.DuckDBPyConnection, data: Path, docs: Path) -> None:
    """Load the files of the three surveys into the four tables."""
    db.execute(TABLES)
    for survey, source in SOURCES.items():
        people, questions, tests, weight, device, frustration = source
        for name, file in (("people", people), ("tests", tests)):
            table = pd.read_sas(
                data / f"{file}.xpt", format="xport", encoding="latin-1"
            )
            db.register(name, table)
        asked = [device, "AUQ191", *([frustration] if frustration else [])]
        db.register(
            "questions", read_columns(data / f"{questions}.xpt", asked, docs)
        )
        db.execute(
            "INSERT INTO person "
            f"SELECT ?, SEQN, RIDSTATR, {weight}, RIDAGEYR FROM people",
            [survey],
        )
        db.execute(
            "INSERT INTO answer "
            f"SELECT ?, SEQN, {device}, AUQ191, {frustration or 'NULL'} "
            "FROM questions",
            [survey],
        )
        db.execute("INSERT INTO listed SELECT ?, SEQN FROM tests", [survey])
        db.execute(
            "INSERT INTO reading SELECT ?, SEQN, name, code FROM ("
            f"UNPIVOT tests ON COLUMNS('^{READINGS}$') "
            "INTO NAME name VALUE code)",
            [survey],
        )


def count_in_sql(data: Path, docs: Path) -> Figures:
    """Return every count, named by its place in the results file."""
    with duckdb.connect() as db:
        fill(db, data, docs)
        db.execute(QUERIES.read_text(encoding="utf-8"))
        figures: Figures = {}
        for view in ("surveys", "steps"):
            for row in db.table(view).df().to_dict("records"):
                survey = row.pop("survey")
                closed = SOURCES[survey][-1] is None
                figures |= {
                    f"{view}/{survey}/{name}": None
                    if closed and name.startswith("question")
                    else value
                    for name, value in row.items()
                }
        for view in ("pilot_answers", "pilot_weighted_shares"):
            (row,) = db.table(view).df().to_dict("records")
            figures |= {f"{view}/{name}": n for name, n in row.items()}
    return figures


def flatten(counts: Mapping[str, Any], place: str = "") -> Figures:
    """Return nested counts as one level, named by their place."""
    flat: Figures = {}
    for name, value in counts.items():
        if isinstance(value, Mapping):
            flat |= flatten(value, f"{place}{name}/")
        else:
            flat[place + name] = value
    return flat


def differences(python: Figures, sql: Figures) -> list[str]:
    """Return a line for every figure that the two versions dispute."""
    lines = []
    for name in sorted(python.keys() | sql.keys()):
        mine, other = python.get(name, "absent"), sql.get(name, "absent")
        if mine == other:
            continue
        numbers = isinstance(mine, float) and isinstance(other, float)
        if numbers and math.isclose(mine, other, rel_tol=TOLERANCE):
            continue
        lines.append(f"{name}: {mine} in Python, {other} in SQL")
    return lines


def audit(stored: Path, data: Path, docs: Path) -> dict[str, int]:
    """Return how many figures agree, and raise if any differs."""
    python = flatten(json.loads(stored.read_text(encoding="utf-8")))
    disputed = differences(python, count_in_sql(data, docs))
    if disputed:
        raise CountsDisagreeError("\n".join(disputed))
    closed = sum(value is None for value in python.values())
    return {
        "figures_that_agree": len(python) - closed,
        "figures_still_closed": closed,
    }


if __name__ == "__main__":
    with record("count_audit", ROOT) as run:
        found = audit(ROOT / "results" / "sample_counts.json", DATA, DOCS)
        run.counts.update(found)
        run.save("count_audit.json", found)
        print(found)
