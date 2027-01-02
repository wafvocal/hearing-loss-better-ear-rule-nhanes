"""Counts the sample again in SQL and compares the two versions.

The SQL version reads the pilot files and every demographics and hearing
file with pandas, where the package uses pyreadstat. The questionnaires
of the two later surveys pass through the package's lock instead, so
their closed answers stay closed here as well.
"""

import os

# One thread, as in the other scripts that fit models.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import json
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any, NamedTuple

import duckdb
import pandas as pd
import pyreadstat

from ear_rule.data_access import read_columns, refuse_closed_answers
from ear_rule.runs import record, text_digest
from run_simulations import DATA, DOCS, ROOT

QUERIES = ROOT / "sql" / "count_audit.sql"


class Source(NamedTuple):
    """The files of one survey and the columns that differ in name."""

    people: str
    questions: str
    tests: str
    weight: str
    device: str
    infections: str | None = None
    # Only the pilot has open frustration answers.
    frustration: str | None = None


SOURCES = {
    "2011-12": Source(
        *("DEMO_G", "AUQ_G", "AUX_G", "WTMEC2YR", "AUQ146"),
        infections="AUQ136",
        frustration="AUQ110",
    ),
    "2015-16": Source(
        *("DEMO_I", "AUQ_I", "AUX_I", "WTMEC2YR", "AUQ146"),
        infections="AUQ136",
    ),
    "2017-20": Source("P_DEMO", "P_AUQ", "P_AUX", "WTMECPRP", "AUQ147"),
}
# Survey values are 0 or far above this.
SMALLEST_VALUE = 1e-70
# First readings and retests at 0.5 to 8 kHz. The second reading at 1
# kHz has the code 1K2 and stays out.
READINGS = "AUX(U(500|1K1|[23468]K)|R(5C|1K1|[23468]K))[RL]"
TABLES = """
CREATE TABLE person (
    survey TEXT, id INTEGER, status INTEGER, weight DOUBLE,
    stratum INTEGER, unit INTEGER, age INTEGER, sex INTEGER, proxy INTEGER,
    PRIMARY KEY (survey, id)
);
CREATE TABLE answer (
    survey TEXT, id INTEGER, device INTEGER, tinnitus INTEGER,
    infections INTEGER, frustration INTEGER,
    PRIMARY KEY (survey, id)
);
CREATE TABLE listed (
    survey TEXT, id INTEGER, PRIMARY KEY (survey, id)
);
CREATE TABLE reading (
    survey TEXT, id INTEGER, name TEXT, code INTEGER,
    PRIMARY KEY (survey, id, name)
);
"""
# The columns that name one line of the model inputs.
PLACES = ("survey", "people", "variable")
# Largest relative difference allowed, for rounding in sums.
TOLERANCE = 1e-10

Figures = dict[str, float | None]


class CountsDisagreeError(RuntimeError):
    """Raised when the SQL counts differ from the stored ones."""


def read_whole(path: Path, docs: Path) -> pd.DataFrame:
    """Return every column of a file, unless it holds a closed answer.

    The pandas reader turns a zero into a tiny positive number, so
    values that small become zero again.
    """
    _, details = pyreadstat.read_xport(str(path), metadataonly=True)
    refuse_closed_answers(path, details.column_names, docs)
    table = pd.read_sas(path, format="xport", encoding="latin-1")
    numbers = table.select_dtypes("number")
    return numbers.mask(numbers.abs() < SMALLEST_VALUE, 0.0)


def fill(db: duckdb.DuckDBPyConnection, data: Path, docs: Path) -> None:
    """Load the files of the three surveys into the four tables."""
    db.execute(TABLES)
    for survey, source in SOURCES.items():
        db.register("people", read_whole(data / f"{source.people}.xpt", docs))
        db.register("tests", read_whole(data / f"{source.tests}.xpt", docs))
        path = data / f"{source.questions}.xpt"
        asked = [source.device, "AUQ191", source.infections]
        db.register(
            "questions",
            read_columns(path, [c for c in asked if c], docs)
            if source.frustration is None
            else read_whole(path, docs),
        )
        db.execute(
            "INSERT INTO person "
            f"SELECT ?, SEQN, RIDSTATR, {source.weight}, SDMVSTRA, SDMVPSU, "
            "RIDAGEYR, RIAGENDR, SIAPROXY FROM people",
            [survey],
        )
        db.execute(
            "INSERT INTO answer "
            f"SELECT ?, SEQN, {source.device}, AUQ191, "
            f"{source.infections or 'NULL'}, "
            f"{source.frustration or 'NULL'} FROM questions",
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
                closed = SOURCES[survey].frustration is None
                figures |= {
                    f"{view}/{survey}/{name}": None
                    if closed and name.startswith("question")
                    else value
                    for name, value in row.items()
                }
        for row in db.table("model_inputs").df().to_dict("records"):
            place = "/".join(row.pop(k) for k in PLACES)
            figures |= {f"model_inputs/{place}/{k}": row[k] for k in row}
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
        if (
            isinstance(mine, float)
            and isinstance(other, float)
            and math.isclose(mine, other, rel_tol=TOLERANCE)
        ):
            continue
        lines.append(f"{name}: {mine} in Python, {other} in SQL")
    return lines


def audit(stored: Path, data: Path, docs: Path) -> dict[str, int | str]:
    """Return how many figures agree, and raise if any differs."""
    text = stored.read_text(encoding="utf-8")
    python = flatten(json.loads(text))
    disputed = differences(python, count_in_sql(data, docs))
    if disputed:
        raise CountsDisagreeError("\n".join(disputed))
    closed = sum(value is None for value in python.values())
    return {
        "figures_that_agree": len(python) - closed,
        "figures_still_closed": closed,
        "audited_file_sha256": text_digest(text),
    }


if __name__ == "__main__":
    with record("count_audit", ROOT) as run:
        found = audit(ROOT / "results" / "sample_counts.json", DATA, DOCS)
        run.counts.update(
            {k: n for k, n in found.items() if isinstance(n, int)}
        )
        run.save("count_audit.json", found)
        print(found)
