"""The main test: does frustration begin below 25 dB?

The formula gives zero impairment to everyone whose ears both average 25
dB or better. If that is right for frustration, hearing level should be
unrelated to frustration within this group. The test therefore uses only
these adults and needs no assumption about hearing loss above 25 dB.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
import pandas as pd

from ear_rule.ear_weight import Estimate, Group, worse_ear_estimate
from ear_rule.hearing import LOW_FENCE
from ear_rule.ordinal import FitError, Floats, fit_ordinal
from ear_rule.surveys import CONFOUNDERS, OLDEST_AGE, Survey

# Per 10 dB; a limit below this means little or no effect.
SMALL_ODDS_RATIO = 1.25
# Hearing levels in dB at 4 to 8 kHz at which the curve bends.
HIGH_BANDS = (
    (0.0, 20.0),
    (20.0, 40.0),
    (40.0, 60.0),
    (60.0, 120.0),
)


def scores_zero(table: pd.DataFrame) -> pd.Series:
    """Return True for included adults with an AMA score of zero."""
    return table["included"] & (table["worse"] <= LOW_FENCE)


def high_tone_curves(table: pd.DataFrame) -> Floats:
    """Return a free curve of 4 to 8 kHz hearing, per 10 dB and ear."""
    return np.column_stack(
        [
            (table[ear].clip(low, high).to_numpy(float) - low) / 10
            for ear in ("high_better", "high_worse")
            for low, high in HIGH_BANDS
        ]
    )


def main_terms(
    table: pd.DataFrame,
    survey: Survey,
    adjusted: bool,
    confounders: bool = False,
) -> Floats:
    """Return the model columns, with the two-ear level last.

    One unit of hearing level is 10 dB. The third version adds the
    measured causes in ``surveys.CONFOUNDERS`` to the adjusted one.
    """
    decades = (table["age"].to_numpy(float) - 45) / 10
    terms = [table["male"].to_numpy(float), decades]
    if survey.age_squared:
        terms.append(decades**2)
    if survey.ages[1] >= OLDEST_AGE:
        terms.append(
            (table["age"].to_numpy(float) >= OLDEST_AGE).astype(float)
        )
    if adjusted:
        terms += [
            table["tinnitus"].to_numpy(float),
            *high_tone_curves(table).T,
        ]
    if confounders:
        terms += [table[name].to_numpy(float) for name in CONFOUNDERS]
    terms.append((table["better"] + table["worse"]).to_numpy(float) / 20)
    return np.column_stack(terms)


def hearing_effect(
    group: Group,
    level: Floats,
    adjusted: bool = False,
    drop: Sequence[str] = (),
    confounders: bool = False,
) -> Estimate:
    """Return the change in log odds of frustration per 10 dB.

    The adjusted version holds tinnitus and hearing at 4 to 8 kHz
    constant, and the third version also the measured causes.
    """
    include = scores_zero(group.table).to_numpy(bool)
    for flag in drop:
        include = include & ~group.table[flag].to_numpy(bool)
    terms = main_terms(
        group.table, group.survey, adjusted or confounders, confounders
    )
    include = include & np.isfinite(terms).all(axis=1) & np.isfinite(level)
    if not include.any():
        msg = "The group holds nobody with a score of zero and an answer."
        raise FitError(msg)
    # Some high-tone bands hold nobody in this group.
    varies = np.ptp(terms[include], axis=0) > 0
    # The tested term always stays, so a constant one is reported as an
    # error.
    varies[-1] = True
    return worse_ear_estimate(
        fit_ordinal(terms[:, varies], level, group.design, include),
        group.design,
    )


class Conclusion(StrEnum):
    """The conclusions for one survey, in the order they are checked."""

    FAILED = "the model could not be fitted"
    BEGINS_BELOW = "frustration rises below 25 dB, also after adjustment"
    CAUSE_OPEN = "frustration rises below 25 dB, before adjustment only"
    OPPOSITE = "frustration falls as hearing worsens"
    LITTLE_EFFECT = "little or no effect below 25 dB"
    INCONCLUSIVE = "inconclusive"


def conclude(main: Estimate | None, adjusted: Estimate | None) -> Conclusion:
    """Return the first row of the decision table that applies."""
    if main is None:
        return Conclusion.FAILED
    if main.above:
        confirmed = adjusted is not None and adjusted.above
        return Conclusion.BEGINS_BELOW if confirmed else Conclusion.CAUSE_OPEN
    if main.below:
        return Conclusion.OPPOSITE
    if main.value + main.limit * main.error < np.log(SMALL_ODDS_RATIO):
        return Conclusion.LITTLE_EFFECT
    return Conclusion.INCONCLUSIVE


@dataclass(frozen=True)
class Result:
    """Both versions of the test for one survey.

    A missing estimate means that its model could not be fitted.
    """

    main: Estimate | None
    adjusted: Estimate | None

    @property
    def conclusion(self) -> Conclusion:
        """Return the conclusion for this survey."""
        return conclude(self.main, self.adjusted)


def evaluate(group: Group, level: Floats) -> Result:
    """Run the main test and its adjusted version on one survey."""
    found: list[Estimate | None] = []
    for adjusted in (False, True):
        try:
            found.append(hearing_effect(group, level, adjusted))
        except (FitError, np.linalg.LinAlgError):
            found.append(None)
    return Result(*found)
