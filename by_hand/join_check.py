"""A second version of the join that keeps one row per person.

The package uses a pandas merge with its checks turned on. This version
checks the respondent numbers itself and then looks each person up.
"""

import pandas as pd


def join_people(people: pd.DataFrame, other: pd.DataFrame) -> pd.DataFrame:
    """Return ``people`` with the columns of ``other`` added.

    Both tables are matched on ``SEQN``. Raise a ``ValueError`` if a
    number appears twice in either table, if ``other`` holds a number
    that ``people`` lacks, or if both tables have a column of the same
    name.
    """
    for name, table in (("first", people), ("second", other)):
        numbers = table["SEQN"]
        repeated = numbers[numbers.duplicated()].unique().tolist()
        if repeated:
            msg = f"The {name} table repeats respondents {repeated}."
            raise ValueError(msg)
    unknown = sorted(set(other["SEQN"]) - set(people["SEQN"]))
    if unknown:
        msg = f"The first table lacks respondents {unknown}."
        raise ValueError(msg)
    shared = [c for c in other if c in people and c != "SEQN"]
    if shared:
        msg = f"Both tables have the columns {shared}."
        raise ValueError(msg)
    # A person whom the second table leaves out gets empty cells.
    found = other.set_index("SEQN").reindex(people["SEQN"])
    return pd.concat([people, found.set_axis(people.index)], axis=1)
