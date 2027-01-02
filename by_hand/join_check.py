"""A join that keeps one row per person, written by hand."""

import pandas as pd


def join_people(people: pd.DataFrame, other: pd.DataFrame) -> pd.DataFrame:
    """Return ``people`` with the columns of ``other`` added.

    Both tables are matched on ``SEQN``. Raise a ``ValueError`` if a
    number appears twice in either table, or if ``other`` holds a number
    that ``people`` lacks.
    """
    raise NotImplementedError
