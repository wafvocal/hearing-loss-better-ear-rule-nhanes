"""Checks that every NHANES table must pass before it is used.

Each column has a list of allowed values, taken from the survey's own
codes. A column without a list is refused, which means a new question
needs its codes written down here first.
"""

from collections.abc import Mapping

import numpy as np
import pandas as pd

from ear_rule.hearing import column_names

PERSON = "SEQN"  # the respondent number that links the files of one survey
TOP_AGE = 80  # recorded for everyone aged 80 or over

_YES_NO = frozenset({1, 2, 7, 9})  # 7 refused, 9 unknown
DEPRESSION_ITEMS = tuple(f"DPQ0{i}0" for i in range(1, 10))
# Levels in dB, with 666 for no response and 888 for not obtained.
_LEVELS = frozenset({*range(-10, 125, 5), 666, 888})
# The strata of the three surveys, which do not overlap.
_STRATA = frozenset({*range(90, 104), *range(119, 134), *range(149, 173)})
ALLOWED: Mapping[str, frozenset[int]] = {
    "RIAGENDR": frozenset({1, 2}),
    "RIDAGEYR": frozenset(range(TOP_AGE + 1)),
    "SDMVSTRA": _STRATA,
    "SDMVPSU": frozenset({1, 2, 3}),
    # Whether someone else answered the interview: 1 yes, 2 no.
    "SIAPROXY": frozenset({1, 2}),
    # Race and Hispanic origin; there is no code 5.
    "RIDRETH3": frozenset({1, 2, 3, 4, 6, 7}),
    # Education, from less than 9th grade (1) to college graduate (5).
    "DMDEDUC2": frozenset({1, 2, 3, 4, 5, 7, 9}),
    # Language of the interview: 1 English, 2 Spanish.
    "SIALANG": frozenset({1, 2}),
    # The nine PHQ-9 items, from 0 (not at all) to 3 (nearly every day).
    **dict.fromkeys(DEPRESSION_ITEMS, frozenset({0, 1, 2, 3, 7, 9})),
    # Ever used firearms.
    "AUQ300": _YES_NO,
    # Ever worked in loud noise, with 3 for never worked. The 2015-16
    # version, AUQ331, adds an opening sentence.
    "AUQ330": frozenset({1, 2, 3, 7, 9}),
    "AUQ331": frozenset({1, 2, 3, 7, 9}),
    # Ever exposed to very loud noise or music outside work.
    "AUQ370": _YES_NO,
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
# The first readings and retests the study uses; the hearing file also
# holds otoscopy and other columns, which have codes of their own.
HEARING_COLUMNS = frozenset(column_names())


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
    fractional = people[people % 1 != 0]
    if len(fractional):
        msg = (
            f"{name} has {len(fractional)} respondent numbers that are not "
            f"whole, such as {_some(fractional)}."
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
        elif column in HEARING_COLUMNS:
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
