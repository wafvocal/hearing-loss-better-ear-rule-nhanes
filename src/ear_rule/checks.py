"""Checks that every NHANES table must pass before it is used.

Each column has a list of allowed values, taken from the survey's own
codes. A column without a list is refused, which means a new question
needs its codes written down here first.
"""

from collections.abc import Mapping

import numpy as np
import pandas as pd

PERSON = "SEQN"  # the respondent number that links the files of one survey
TOP_AGE = 80  # recorded for everyone aged 80 or over

_YES_NO = frozenset({1, 2, 7, 9})  # 7 refused, 9 unknown
# Levels in dB, with 666 for no response and 888 for not obtained.
_LEVELS = frozenset({*range(-10, 125, 5), 666, 888})
_WHOLE_NUMBERS = frozenset(range(1, 1000))
ALLOWED: Mapping[str, frozenset[int]] = {
    "RIAGENDR": frozenset({1, 2}),
    "RIDAGEYR": frozenset(range(TOP_AGE + 1)),
    "SDMVSTRA": _WHOLE_NUMBERS,
    "SDMVPSU": frozenset({1, 2, 3}),
    # Whether someone else answered the interview: 1 yes, 2 no.
    "SIAPROXY": frozenset({1, 2}),
    # General hearing, from 1 (excellent) to 6 (deaf).
    "AUQ054": frozenset({1, 2, 3, 4, 5, 6, 77, 99}),
    # Frustration, from 1 (always) to 5 (never).
    "AUQ110": frozenset({1, 2, 3, 4, 5, 7, 9}),
    "AUQ136": _YES_NO,
    "AUQ146": _YES_NO,
    "AUQ147": _YES_NO,
    "AUQ191": _YES_NO,
}
WEIGHTS = ("WTMEC2YR", "WTMECPRP")
# Never missing.
COMPLETE = ("RIAGENDR", "RIDAGEYR", "SDMVSTRA", "SDMVPSU", *WEIGHTS)
HEARING_PREFIXES = ("AUXU", "AUXR")


class DataCheckError(ValueError):
    """Raised when a table breaks a rule the analysis depends on."""


def _some(values: pd.Series) -> str:
    return ", ".join(f"{v:g}" for v in sorted(values.unique())[:5])


def one_row_per_person(table: pd.DataFrame, name: str) -> None:
    """Raise if a person is repeated or lacks a respondent number."""
    people = table[PERSON]
    if people.isna().any():
        msg = (
            f"{name} has {int(people.isna().sum())} rows without a "
            "respondent number."
        )
        raise DataCheckError(msg)
    repeated = people[people.duplicated()]
    if len(repeated):
        msg = (
            f"{name} repeats {repeated.nunique()} people, such as "
            f"{_some(repeated)}."
        )
        raise DataCheckError(msg)


def allowed_values(table: pd.DataFrame, name: str) -> None:
    """Raise if a column holds an unlisted value or a forbidden gap."""
    for column in table.columns.drop(PERSON):
        values = table[column]
        known = values.dropna()
        if column in COMPLETE and len(known) < len(values):
            msg = (
                f"{column} in {name} is missing for "
                f"{len(values) - len(known)} people."
            )
            raise DataCheckError(msg)
        if column in WEIGHTS:
            odd = known[~((known >= 0) & (known < np.inf))]
        elif column in ALLOWED:
            odd = known[~known.isin(ALLOWED[column])]
        elif column.startswith(HEARING_PREFIXES):
            odd = known[~known.isin(_LEVELS)]
        else:
            msg = (
                f"{column} in {name} has no list of allowed values in "
                "checks.py."
            )
            raise DataCheckError(msg)
        if len(odd):
            msg = (
                f"{column} in {name} holds {len(odd)} unexpected values, "
                f"such as {_some(odd)}."
            )
            raise DataCheckError(msg)


def add_columns(
    people: pd.DataFrame, other: pd.DataFrame, name: str
) -> pd.DataFrame:
    """Add another file's columns, keeping one row per person."""
    strangers = other.loc[~other[PERSON].isin(people[PERSON]), PERSON]
    if len(strangers):
        msg = (
            f"{name} has {len(strangers)} people outside the "
            "demographics file."
        )
        raise DataCheckError(msg)
    return people.merge(other, on=PERSON, how="left", validate="one_to_one")
