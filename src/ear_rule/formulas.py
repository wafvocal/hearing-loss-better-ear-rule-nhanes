"""Compares two-ear scoring formulas, for the plan's third question.

A formula has a starting level and a share for the worse ear. It can
predict well and still be the wrong one, so the parts here measure both:
which formula predicts best, and what a wrong pick costs.
"""

from collections.abc import Mapping, Sequence
from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray
from scipy import stats

from ear_rule.ear_weight import RULE_SHARE, score_bends
from ear_rule.hearing import LOW_FENCE, SLOPE
from ear_rule.ordinal import Design, Floats
from ear_rule.prediction import (
    CUTOFFS,
    FOLDS,
    Model,
    chance_above,
    error_of,
    survey_mean,
    train,
)
from ear_rule.simulate import UNIT_SPREAD

STARTS = (10.0, 15.0, 20.0, 25.0, 30.0)
SHARES = (0.10, RULE_SHARE, 0.20, 0.25, 0.35, 0.50)
# The level at which one ear reaches 100 points in the AMA formula.
FULL_LEVEL = LOW_FENCE + 100 / SLOPE
LARGE_CHANGE = 5.0  # points of the two-ear score
CONFIDENCE = 0.95


class Formula(NamedTuple):
    """A scoring formula for two ears.

    Lowering the start at the AMA slope also lowers the level where an
    ear reaches 100 points. With ``same_end``, the slope changes and
    that level stays where the AMA formula has it.
    """

    start: float
    share: float
    same_end: bool = False

    @property
    def slope(self) -> float:
        """Return the points each dB adds to the score of one ear."""
        if self.same_end:
            return 100 / (FULL_LEVEL - self.start)
        return SLOPE


AMA = Formula(LOW_FENCE, RULE_SHARE)
GRID = tuple(Formula(start, share) for start in STARTS for share in SHARES)


def two_ear_score(better: Floats, worse: Floats, formula: Formula) -> Floats:
    """Return the score of both ears together, from 0 to 100."""
    one, other = (
        np.clip(formula.slope * (ear - formula.start), 0.0, 100.0)
        for ear in (better, worse)
    )
    score: Floats = (1 - formula.share) * one + formula.share * other
    return score


def formula_terms(
    shared: Floats, better: Floats, worse: Floats, formula: Formula
) -> Floats:
    """Return a formula's model columns, after the shared ones."""
    score = two_ear_score(better, worse, formula)
    return np.column_stack([shared, *score_bends(score)])


def first_lowest(errors: Floats) -> int:
    """Return the place of the lowest error, the first one in a tie."""
    return int(np.argmin(errors))


def average_chance(log_odds: Floats) -> Floats:
    """Return the chance of an answer above each cutoff.

    People in one sampling unit share part of their answer in the
    simulations, and this averages over that part.
    """
    nodes, weights = np.polynomial.hermite_e.hermegauss(9)
    chance: Floats = np.zeros_like(log_odds)
    for n, w in zip(nodes, weights / weights.sum(), strict=True):
        chance += w / (1 + np.exp(-(log_odds + UNIT_SPREAD * n)))
    return chance


def excess_errors(
    columns: Mapping[str, Floats],
    trained: Mapping[str, Model],
    truth: Floats,
    design: Design,
) -> Floats:
    """Return each model's expected error above that of the truth."""
    miss = np.column_stack(
        [
            ((chance_above(columns[m], *t) - truth) ** 2).mean(axis=1)
            for m, t in trained.items()
        ]
    )
    return survey_mean(design, miss)[0]


def train_without_noise(
    columns: Mapping[str, Floats], truth: Floats, design: Design
) -> dict[str, Model]:
    """Train on the true chances in place of drawn answers.

    Everyone enters once per answer, weighted by its true chance.
    """
    people, answers = len(truth), len(CUTOFFS) + 1
    edges = np.column_stack([np.ones(people), truth, np.zeros(people)])
    share = (edges[:, :-1] - edges[:, 1:]).ravel()
    each = np.repeat(np.arange(people), answers)
    repeated = Design(
        design.weight[each] * share, design.stratum[each], design.unit[each]
    )
    return train(
        {name: terms[each] for name, terms in columns.items()},
        np.tile(np.arange(float(answers)), people),
        repeated,
        share > 0,
    )


def grouped_errors(
    columns: Sequence[Floats],
    level: Floats,
    design: Design,
    known: NDArray[np.bool_],
    folds: NDArray[np.int64],
) -> tuple[Floats, Floats]:
    """Return every formula's error, and that of picking the best one.

    The first result has a row per person and a column per formula, from
    models that never saw the person's fold. In the second, the formula
    itself is also picked without that fold: each candidate is compared
    on the other folds, by models that saw neither fold.
    """
    fold = folds[design.unit]
    named = {str(i): terms for i, terms in enumerate(columns)}
    weight = design.weight

    def errors(
        trained: dict[str, Model], people: NDArray[np.bool_]
    ) -> Floats:
        return np.column_stack(
            [
                error_of(chance_above(named[m][people], *t), level[people])
                for m, t in trained.items()
            ]
        )

    # Weighted error totals on fold j, from training without j and k.
    inner = np.zeros((FOLDS, FOLDS, len(columns)))
    for k in range(FOLDS):
        for j in range(k):
            fitted = known & (fold != k) & (fold != j)
            trained = train(named, level, design, fitted)
            for held, away in ((j, k), (k, j)):
                people = known & (fold == held)
                inner[away, held] = weight[people] @ errors(trained, people)
    every = np.full((len(level), len(columns)), np.nan)
    best = np.full(len(level), np.nan)
    for k in range(FOLDS):
        people = known & (fold == k)
        trained = train(named, level, design, known & (fold != k))
        every[people] = errors(trained, people)
        best[people] = every[people, first_lowest(inner[k].sum(axis=0))]
    return every, best


def rate_interval(count: int, runs: int) -> tuple[float, float]:
    """Return the exact 95% interval of a simulated rate."""
    tail = (1 - CONFIDENCE) / 2
    low = stats.beta.ppf(tail, count, runs - count + 1) if count else 0.0
    high = (
        stats.beta.ppf(1 - tail, count + 1, runs - count)
        if count < runs
        else 1.0
    )
    return float(low), float(high)
