"""Measures how alike two groups are, and corrects for people left out.

Some adults due a hearing test have no complete one. If they differ from
the rest, leaving them out can tilt a result. The weights here let the
tested adults stand for everyone who was due a test.
"""

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from ear_rule.ordinal import Design, Floats, fit_ordinal
from ear_rule.surveys import CONFOUNDERS

# General hearing rating (AUQ054), with excellent as the reference.
RATINGS: Mapping[str, tuple[int, ...]] = {
    "rated good": (2,),
    "rated a little trouble": (3,),
    "rated worse": (4, 5, 6),
}


def effective_people(weight: Floats) -> float:
    """Return the number of equally weighted people worth as much."""
    return float(weight.sum() ** 2 / (weight**2).sum())


def differences(
    first: pd.DataFrame, second: pd.DataFrame, names: Sequence[str]
) -> dict[str, float]:
    """Return weighted gaps between two groups, in standard deviations.

    Both tables hold a ``weight`` column. People without a value are
    left out of that row.
    """
    found = {}
    for name in names:
        means, spreads = [], []
        for table in (first, second):
            value = table[name].to_numpy(float)
            known = np.isfinite(value)
            weight = table["weight"].to_numpy(float)[known]
            mean = np.average(value[known], weights=weight)
            means.append(mean)
            spreads.append(
                np.average((value[known] - mean) ** 2, weights=weight)
            )
        spread = float(np.mean(spreads)) ** 0.5
        gap = float(means[1] - means[0])
        if not spread and gap:
            msg = f"{name} differs between groups and never varies in them."
            raise ValueError(msg)
        found[name] = gap / spread if spread else 0.0
    return found


def completeness_terms(
    table: pd.DataFrame, depression: bool = False
) -> Floats:
    """Return what the chance of a complete hearing test depends on.

    An unknown answer counts as no, and one further column marks people
    with any unknown answer. ``depression`` adds the PHQ-9 score and a
    mark for people without one.
    """
    decades = (table["age"].to_numpy(float) - 45) / 10
    causes = table[list(CONFOUNDERS)]
    ratings = [
        table["rating"].isin(codes).to_numpy(float)
        for codes in RATINGS.values()
    ]
    known = causes.notna().all(axis=1) & table["rating"].between(1, 6)
    return np.column_stack(
        [
            table["male"].to_numpy(float),
            decades,
            decades**2,
            causes.fillna(0).to_numpy(float),
            *ratings,
            (~known).to_numpy(float),
            *(
                [
                    table["depression"].fillna(0).to_numpy(float),
                    table["depression"].isna().to_numpy(float),
                ]
                if depression
                else []
            ),
        ]
    )


def completeness_weights(
    table: pd.DataFrame, design: Design, depression: bool = False
) -> tuple[Floats, Floats]:
    """Return weights that stand for everyone due a hearing test.

    The chance of a complete test comes from a survey-weighted logistic
    model among the adults who were due one. Each tested adult's weight
    is divided by that chance. The chances are returned as well, and
    everyone else keeps their weight.
    """
    due = table["eligible"].to_numpy(bool)
    done = table["complete"].to_numpy(bool)
    terms = completeness_terms(table, depression)
    varies: NDArray[np.bool_] = np.ptp(terms[due], axis=0) > 0
    terms = terms[:, varies]
    fit = fit_ordinal(terms, done.astype(float), design, due)
    chance: Floats = 1 / (1 + np.exp(fit.thresholds[0] - terms @ fit.beta))
    weight = np.where(done, design.weight / chance, design.weight)
    return weight / weight.mean(), np.where(due, chance, np.nan)
