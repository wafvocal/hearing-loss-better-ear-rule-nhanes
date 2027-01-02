"""The ear-weight models and the range of worse-ear shares they allow.

The plan reports the range of shares the data allow. The decision table
of an earlier ear-weight test is kept below, because its simulations
are the evidence that led the plan to replace it; ruling out a share
says nothing for or against 5:1.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

import numpy as np
import pandas as pd
from scipy import stats

from ear_rule.hearing import LOW_FENCE, impairment
from ear_rule.ordinal import Design, Fit, Floats, fit_ordinal
from ear_rule.surveys import OLDEST_AGE, Survey

Test = Literal["score", "shape"]
RULE_SHARE = 1 / 6  # the worse ear's share in the AMA formula
# The large share that the earlier ear-weight test tried to rule out.
LARGE_SHARE = 0.35
ALPHA = 0.025  # one-sided
DIFFERENCE_ALPHA = 0.05  # two-sided, for a difference between the surveys
# AMA points at which the score curve changes slope.
SCORE_KNOTS = (2.5, 10.0, 30.0)
# Hearing levels in dB at which the shape check bends.
EAR_BANDS = ((10.0, 20.0), (20.0, 30.0), (30.0, 45.0), (45.0, 120.0))


def score_curve(
    better: Floats, worse: Floats, share: float, start: float = LOW_FENCE
) -> list[Floats]:
    """Return the two-ear score as a curve of straight segments.

    One unit is 10 points of impairment.
    """
    return score_bends(
        (1 - share) * impairment(better, start)
        + share * impairment(worse, start)
    )


def score_bends(score: Floats) -> list[Floats]:
    """Return a two-ear score as straight segments, per 10 points."""
    return [
        score / 10,
        *(np.maximum(score - knot, 0) / 10 for knot in SCORE_KNOTS),
    ]


def ear_curve(better: Floats, worse: Floats, share: float) -> list[Floats]:
    """Return a free curve per ear, with the ears at a fixed share."""
    terms = []
    for low, high in EAR_BANDS:
        in_better, in_worse = (
            np.clip(v, low, high) - low for v in (better, worse)
        )
        terms.append(((1 - share) * in_better + share * in_worse) / 10)
    return terms


def model_terms(
    table: pd.DataFrame,
    survey: Survey,
    test: Test = "score",
    share: float = RULE_SHARE,
    extra: Sequence[str] = (),
) -> Floats:
    """Return the model columns, with the tested worse-ear term last."""
    better, worse = (
        table["better"].to_numpy(float),
        table["worse"].to_numpy(float),
    )
    decades = (table["age"].to_numpy(float) - 45) / 10
    terms = [table[name].to_numpy(float) for name in ("male", *extra)] + [
        decades
    ]
    if survey.age_squared:
        terms.append(decades**2)
    if survey.ages[1] >= OLDEST_AGE:
        terms.append(
            (table["age"].to_numpy(float) >= OLDEST_AGE).astype(float)
        )
    terms += score_curve(better, worse, share)
    if test == "shape":
        terms += ear_curve(better, worse, share)
        terms.append(np.maximum(worse - EAR_BANDS[0][0], 0) / 10)
    else:
        terms.append(impairment(worse) / 10)
    return np.column_stack(terms)


@dataclass(frozen=True)
class Estimate:
    """One coefficient, its standard error and degrees of freedom."""

    value: float
    error: float
    freedom: float

    @property
    def t(self) -> float:
        """Return the value divided by its standard error."""
        return self.value / self.error

    @property
    def limit(self) -> float:
        """Return the one-sided 2.5% limit of the t distribution."""
        return float(stats.t.ppf(1 - ALPHA, self.freedom))

    @property
    def above(self) -> bool:
        """Return True if the value is above zero beyond the limit."""
        return self.t > self.limit

    @property
    def below(self) -> bool:
        """Return True if the value is below zero beyond the limit."""
        return self.t < -self.limit


def worse_ear_estimate(fit: Fit, design: Design) -> Estimate:
    """Return the tested worse-ear coefficient of one fitted survey."""
    return Estimate(
        float(fit.beta[-1]),
        float(np.sqrt(fit.covariance[-1, -1])),
        design.degrees_of_freedom(),
    )


def pool(estimates: Sequence[Estimate]) -> Estimate:
    """Return the average weighted by inverse variance.

    The degrees of freedom follow Welch and Satterthwaite.
    """
    precision = np.array([1 / e.error**2 for e in estimates])
    values = np.array([e.value for e in estimates])
    freedom = np.array([e.freedom for e in estimates])
    return Estimate(
        float(precision @ values / precision.sum()),
        float(precision.sum() ** -0.5),
        float(precision.sum() ** 2 / (precision**2 / freedom).sum()),
    )


def difference_p(first: Estimate, second: Estimate) -> float:
    """Return the two-sided p value for a survey difference."""
    variances = first.error**2, second.error**2
    freedom = sum(variances) ** 2 / (
        variances[0] ** 2 / first.freedom + variances[1] ** 2 / second.freedom
    )
    t = (first.value - second.value) / sum(variances) ** 0.5
    return float(2 * stats.t.sf(abs(t), freedom))


@dataclass(frozen=True)
class Group:
    """One survey ready for testing, with a row per examined person."""

    table: pd.DataFrame
    survey: Survey
    design: Design

    @classmethod
    def prepare(cls, table: pd.DataFrame, survey: Survey) -> "Group":
        """Return the survey table with its design."""
        return cls(table, survey, Design.from_table(table))

    def estimate(
        self,
        level: Floats,
        test: Test = "score",
        share: float = RULE_SHARE,
        extra: Sequence[str] = (),
        drop: Sequence[str] = (),
    ) -> Estimate:
        """Fit one version of the test.

        People flagged in any of the ``drop`` columns are left out.
        """
        include = self.table["included"].to_numpy(bool)
        for flag in drop:
            include = include & ~self.table[flag].to_numpy(bool)
        for name in extra:
            include = include & self.table[name].notna().to_numpy(bool)
        terms = model_terms(self.table, self.survey, test, share, extra)
        return worse_ear_estimate(
            fit_ordinal(terms, level, self.design, include), self.design
        )


@dataclass(frozen=True)
class Findings:
    """The results behind the earlier ear-weight test's conclusion.

    The first five come from the shape test, which allows any starting
    level and any curve. The last comes from the score test and answers
    a separate question: whether the formula misses information in the
    worse ear, for whatever reason.
    """

    everyone: Estimate
    with_tinnitus: Estimate
    without_devices: Estimate  # also adjusted for tinnitus
    against_large_share: Estimate  # also adjusted for tinnitus
    surveys_differ_p: float
    score: Estimate


class Conclusion(StrEnum):
    """The rows of the earlier test's table, in the order checked."""

    SURVEYS_DIFFER = "surveys differ"
    WORSE_EAR_COUNTS_MORE = "worse ear counts for more"
    MORE_UNCONFIRMED = "more, but tinnitus or device users could explain it"
    WORSE_EAR_COUNTS_LESS = "worse ear counts for less"
    LARGE_SHARE_RULED_OUT = "0.35 ruled out"
    INCONCLUSIVE = "inconclusive"


def evaluate(groups: Sequence[Group], levels: Sequence[Floats]) -> Findings:
    """Run every test the earlier table needs on two surveys."""
    pairs = list(zip(groups, levels, strict=True))
    tinnitus, no_devices = ("tinnitus",), ("device_or_unknown",)
    each = [g.estimate(y, "shape") for g, y in pairs]
    return Findings(
        everyone=pool(each),
        with_tinnitus=pool(
            [g.estimate(y, "shape", extra=tinnitus) for g, y in pairs]
        ),
        without_devices=pool(
            [
                g.estimate(y, "shape", extra=tinnitus, drop=no_devices)
                for g, y in pairs
            ]
        ),
        against_large_share=pool(
            [
                g.estimate(y, "shape", LARGE_SHARE, extra=tinnitus)
                for g, y in pairs
            ]
        ),
        surveys_differ_p=difference_p(each[0], each[1]),
        score=pool([g.estimate(y) for g, y in pairs]),
    )


def conclude(found: Findings) -> Conclusion:
    """Return the first row of the earlier table that applies."""
    if found.surveys_differ_p < DIFFERENCE_ALPHA:
        return Conclusion.SURVEYS_DIFFER
    if found.everyone.above:
        if found.with_tinnitus.above and found.without_devices.above:
            return Conclusion.WORSE_EAR_COUNTS_MORE
        return Conclusion.MORE_UNCONFIRMED
    if found.everyone.below and found.with_tinnitus.below:
        return Conclusion.WORSE_EAR_COUNTS_LESS
    if found.against_large_share.below and not found.with_tinnitus.below:
        return Conclusion.LARGE_SHARE_RULED_OUT
    return Conclusion.INCONCLUSIVE


def shares_kept(
    groups: Sequence[Group],
    levels: Sequence[Floats],
    grid: Floats,
    test: Test = "score",
    extra: Sequence[str] = (),
) -> list[float]:
    """Return the worse-ear shares allowed at 95% confidence."""
    kept = []
    for share in grid:
        found = pool(
            [
                g.estimate(y, test=test, share=float(share), extra=extra)
                for g, y in zip(groups, levels, strict=True)
            ]
        )
        if not (found.above or found.below):
            kept.append(round(float(share), 4))
    return kept
