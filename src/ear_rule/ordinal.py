"""Survey-weighted proportional-odds regression.

The variance follows the survey design.

The model is the cumulative logit: the log odds of answering above level
k are ``x @ beta`` minus a threshold that rises with k. Coefficients
maximize the weighted likelihood. Their variance is the
Taylor-linearized sandwich for strata and sampling units, which treats
units as drawn with replacement within each stratum, as the CDC
recommends for the public NHANES files.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.typing import NDArray

Floats = NDArray[np.float64]
MAX_STEPS = 60
TOLERANCE = 1e-9
# Trial steps past this overflow, so they are shortened.
SMALLEST_PROBABILITY = 1e-100
# Largest standard deviation of the fitted log odds. Real answers stay
# far below it.
LARGEST_SPREAD = 10.0


class FitError(RuntimeError):
    """Raised when the model has no finite, stable solution."""


@dataclass(frozen=True)
class Design:
    """Weights, strata and sampling units of every examined person."""

    weight: Floats
    stratum: NDArray[np.int64]
    # Numbered across strata, so each code names one unit.
    unit: NDArray[np.int64]

    @classmethod
    def from_table(cls, table: pd.DataFrame) -> "Design":
        """Return a table's survey design, with a mean weight of one."""
        weight = table["weight"].to_numpy(dtype=float)
        stratum = pd.factorize(table["stratum"])[0].astype(np.int64)
        pairs = pd.MultiIndex.from_frame(table[["stratum", "unit"]])
        return cls(
            weight / weight.mean(),
            stratum,
            pd.factorize(pairs)[0].astype(np.int64),
        )

    def degrees_of_freedom(self) -> int:
        """Return sampling units minus strata."""
        return len(np.unique(self.unit)) - len(np.unique(self.stratum))

    def stratum_of_units(self) -> NDArray[np.int64]:
        """Return the stratum of each unit code, and refuse gaps."""
        units, first = np.unique(self.unit, return_index=True)
        if not np.array_equal(units, np.arange(len(units))):
            msg = "Sampling units must be numbered from zero without gaps."
            raise FitError(msg)
        strata: NDArray[np.int64] = self.stratum[first]
        return strata


@dataclass(frozen=True)
class Fit:
    """A fitted model, with its covariance, deviance and thresholds."""

    beta: Floats
    covariance: Floats
    deviance: float
    thresholds: Floats

    def t(self, index: int = -1) -> float:
        """Return one coefficient divided by its standard error."""
        return float(
            self.beta[index] / np.sqrt(self.covariance[index, index])
        )


def _pieces(
    theta: Floats, eta: Floats, level: NDArray[np.int64]
) -> tuple[Floats, Floats, Floats, Floats, Floats]:
    """Return each person's probability and its derivatives.

    The derivatives are the densities and slopes at the two limits of
    the answer that the person gave.
    """
    limits = np.concatenate([[-np.inf], theta, [np.inf]])
    upper, lower = limits[level + 1] - eta, limits[level] - eta
    upper_cdf, lower_cdf = (
        1 / (1 + np.exp(-np.clip(v, -700, 700))) for v in (upper, lower)
    )
    upper_cdf = np.where(np.isposinf(upper), 1.0, upper_cdf)
    lower_cdf = np.where(np.isneginf(lower), 0.0, lower_cdf)
    upper_pdf, lower_pdf = (
        upper_cdf * (1 - upper_cdf),
        lower_cdf * (1 - lower_cdf),
    )
    probability = np.maximum(upper_cdf - lower_cdf, 1e-300)
    return (
        probability,
        upper_pdf,
        lower_pdf,
        upper_pdf * (1 - 2 * upper_cdf),
        lower_pdf * (1 - 2 * lower_cdf),
    )


def _log_likelihood(
    theta: Floats,
    beta: Floats,
    x: Floats,
    level: NDArray[np.int64],
    weight: Floats,
) -> float:
    """Return the weighted log likelihood.

    It is minus infinity if the chance of any answer given is zero.
    """
    probability = _pieces(theta, x @ beta, level)[0]
    if float(np.min(probability)) < SMALLEST_PROBABILITY:
        return -np.inf
    return float(weight @ np.log(probability))


def _derivatives(
    theta: Floats,
    beta: Floats,
    x: Floats,
    level: NDArray[np.int64],
    weight: Floats,
) -> tuple[float, Floats, Floats]:
    """Return the log likelihood, scores and information matrix."""
    cuts = len(theta)
    p, du, dl, su, sl = _pieces(theta, x @ beta, level)
    pick = np.eye(cuts + 2)[:, 1:-1]  # rows for the outer limits are zero
    at_upper, at_lower = pick[level + 1], pick[level]
    a, b = du / p, dl / p
    score = np.hstack(
        [
            (weight * a)[:, None] * at_upper
            - (weight * b)[:, None] * at_lower,
            (weight * (b - a))[:, None] * x,
        ]
    )
    upper, lower, both = (
        weight * (a**2 - su / p),
        weight * (b**2 + sl / p),
        weight * a * b,
    )
    cross = (at_upper * both[:, None]).T @ at_lower
    thresholds = (
        (at_upper * upper[:, None]).T @ at_upper
        + (at_lower * lower[:, None]).T @ at_lower
        - cross
        - cross.T
    )
    mixed = -(at_upper.T @ (x * (upper - both)[:, None])) - at_lower.T @ (
        x * (lower - both)[:, None]
    )
    terms = (x * (upper + lower - 2 * both)[:, None]).T @ x
    information = np.block([[thresholds, mixed], [mixed.T, terms]])
    return float(weight @ np.log(p)), score, information


def linearized_covariance(
    score: Floats,
    information: Floats,
    design: Design,
    rows: NDArray[np.int64],
) -> Floats:
    """Return the sandwich covariance from per-person scores.

    ``rows`` marks the people the scores belong to.

    Units with nobody in the group count as zero totals, which keeps the
    full design.
    """
    stratum_of = design.stratum_of_units()
    totals = np.zeros((len(stratum_of), score.shape[1]))
    np.add.at(totals, design.unit[rows], score)
    middle = np.zeros((score.shape[1],) * 2)
    for stratum in np.unique(stratum_of):
        block = totals[stratum_of == stratum]
        if len(block) < 2:
            msg = (
                f"Stratum {stratum} has one sampling unit, so its variance "
                "is undefined."
            )
            raise FitError(msg)
        centered = block - block.mean(axis=0)
        middle += len(block) / (len(block) - 1) * centered.T @ centered
    bread = np.linalg.inv(information)
    covariance: Floats = bread @ middle @ bread
    return covariance


def fit_ordinal(
    x: Floats,
    level: Floats,
    design: Design,
    include: NDArray[np.bool_] | None = None,
) -> Fit:
    """Fit the model to the included people with a known answer.

    ``x`` and ``level`` hold one row per examined person; excluded rows
    may contain anything.
    """
    known = (
        np.isfinite(level)
        if include is None
        else include & np.isfinite(level)
    )
    rows = np.flatnonzero(known)
    values = x[rows]
    if not np.isfinite(values).all():
        msg = "An included person lacks a value for one of the model terms."
        raise FitError(msg)
    weight = design.weight[rows]
    answers, codes = np.unique(level[rows], return_inverse=True)
    codes = codes.astype(np.int64)
    center, scale = values.mean(axis=0), values.std(axis=0)
    if (scale == 0).any():
        msg = "A model term has the same value for everyone."
        raise FitError(msg)
    z = (values - center) / scale
    shares = np.cumsum(np.bincount(codes, weight))[:-1] / weight.sum()
    theta, beta = np.log(shares / (1 - shares)), np.zeros(z.shape[1])
    cuts = len(answers) - 1
    current, score, information = _derivatives(theta, beta, z, codes, weight)
    for _ in range(MAX_STEPS):
        step = np.linalg.solve(information, score.sum(axis=0))
        size = 1.0
        while True:
            new_theta, new_beta = (
                theta + size * step[:cuts],
                beta + size * step[cuts:],
            )
            if (np.diff(new_theta) > 0).all():
                trial = _log_likelihood(new_theta, new_beta, z, codes, weight)
                if trial >= current - TOLERANCE:
                    break
            size /= 2
            if size < 1e-8:
                msg = "The fit stopped improving before it converged."
                raise FitError(msg)
        gain = trial - current
        theta, beta = new_theta, new_beta
        current, score, information = _derivatives(
            theta, beta, z, codes, weight
        )
        if abs(gain) < TOLERANCE * (abs(current) + 1):
            break
    else:
        msg = f"The fit did not converge in {MAX_STEPS} steps."
        raise FitError(msg)
    if float(np.std(z @ beta)) > LARGEST_SPREAD:
        msg = (
            "The model separates the answers almost perfectly, so its "
            "effects are undefined."
        )
        raise FitError(msg)
    covariance = linearized_covariance(score, information, design, rows)[
        cuts:, cuts:
    ]
    return Fit(
        beta / scale,
        covariance / np.outer(scale, scale),
        -2 * current,
        theta + float(center @ (beta / scale)),
    )


def jackknife_covariance(
    x: Floats,
    level: Floats,
    design: Design,
    include: NDArray[np.bool_] | None = None,
) -> Floats:
    """Return the covariance by leaving out one unit at a time.

    This stratified jackknife is a slower check on the main formula.
    """
    full = fit_ordinal(x, level, design, include).beta
    stratum_of = design.stratum_of_units()
    total = np.zeros((len(full),) * 2)
    for unit, stratum in enumerate(stratum_of):
        count = int((stratum_of == stratum).sum())
        weight = np.where(design.unit == unit, 0.0, design.weight)
        weight = np.where(
            (design.stratum == stratum) & (design.unit != unit),
            weight * count / (count - 1),
            weight,
        )
        keep = (design.unit != unit) & (True if include is None else include)
        gap = (
            fit_ordinal(
                x, level, Design(weight, design.stratum, design.unit), keep
            ).beta
            - full
        )
        total += (count - 1) / count * np.outer(gap, gap)
    return total
