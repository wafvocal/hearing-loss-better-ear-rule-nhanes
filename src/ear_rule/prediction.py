"""Predicts frustration from hearing, for the plan's second question.

Every model is a proportional-odds regression with sex and age. The
models differ in how they use the two ears. They are trained on the
pilot, stored, and scored on a later survey by the ranked probability
score, both as trained and with their cutoffs refitted on that survey.
"""

import itertools
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy import special, stats

from ear_rule import ear_weight
from ear_rule.ear_weight import ALPHA, RULE_SHARE
from ear_rule.hearing import impairment
from ear_rule.ordinal import Design, FitError, Floats, fit_ordinal
from ear_rule.simulate import OLDEST_PILOT_AGE

FORMULAS = {  # start in dB and the worse ear's share
    "25 dB, 5:1": (25.0, RULE_SHARE),
    "15 dB, 5:1": (15.0, RULE_SHARE),
    "25 dB, equal ears": (25.0, 0.5),
    "15 dB, equal ears": (15.0, 0.5),
}
REFERENCE, CHALLENGER = "25 dB, 5:1", "average and gap, 6 terms"
NO_HEARING, NOTHING = "sex and age only", "no predictors"
# Hearing levels in dB at which the models without a formula bend.
BANDS = (-10.0, 10.0, 20.0, 30.0, 45.0, 120.0)
WIDE_BANDS = (-10.0, 15.0, 35.0, 120.0)
FOLDS = 5
CUTOFFS = np.arange(4)  # above never, seldom, half the time and usually
GROUPS = 5  # of predicted chance, in the calibration check


class Model(NamedTuple):
    """A trained model: one slope per column and four cutoffs."""

    beta: Floats
    cutoffs: Floats


def segments(level: Floats, edges: Sequence[float]) -> list[Floats]:
    """Return straight segments of a hearing level, per 10 dB."""
    return [
        (np.clip(level, low, high) - low) / 10
        for low, high in itertools.pairwise(edges)
    ]


def models(table: pd.DataFrame, background: bool = True) -> dict[str, Floats]:
    """Return the columns of every model, each with sex and age.

    Without ``background`` the models keep their hearing columns alone,
    and the model without hearing is left out.
    """
    better, worse = (
        table["better"].to_numpy(float),
        table["worse"].to_numpy(float),
    )
    decades = (
        np.minimum(table["age"].to_numpy(float), OLDEST_PILOT_AGE) - 45
    ) / 10
    shared = [table["male"].to_numpy(float), decades, decades**2]
    middle, gap = (better + worse) / 2, (worse - better) / 10
    formulas = {
        name: ear_weight.score_curve(better, worse, share, start)
        for name, (start, share) in FORMULAS.items()
    }
    hearing = {
        NO_HEARING: [],
        **formulas,
        "25 dB, free ear weight": [
            *formulas[REFERENCE],
            impairment(worse) / 10,
        ],
        "each ear, 10 terms": segments(better, BANDS)
        + segments(worse, BANDS),
        CHALLENGER: [*segments(middle, BANDS), gap],
        "average and gap, 4 terms": [*segments(middle, WIDE_BANDS), gap],
    }
    if not background:
        del hearing[NO_HEARING]
        shared = []
    return {
        name: np.column_stack(shared + terms)
        for name, terms in hearing.items()
    }


def chance_above(terms: Floats, beta: Floats, cutoffs: Floats) -> Floats:
    """Return each person's chance of answering above each cutoff."""
    chance: Floats = 1 / (
        1 + np.exp(-((terms @ beta)[:, None] - cutoffs[None, :]))
    )
    return chance


def error_of(chance: Floats, level: Floats) -> Floats:
    """Return each person's ranked probability score (low is good).

    ``chance`` holds the predicted chance of an answer above each of the
    four cutoffs.
    """
    if not np.isin(level, np.arange(5)).all():
        msg = "Every scored person needs an answer from 0 to 4."
        raise ValueError(msg)
    if chance.shape != (len(level), len(CUTOFFS)):
        msg = "Every scored person needs a chance at each of four cutoffs."
        raise ValueError(msg)
    if not ((chance >= 0) & (chance <= 1)).all():
        msg = "A predicted chance is missing or outside 0 to 1."
        raise ValueError(msg)
    if (np.diff(chance, axis=1) > 0).any():
        msg = "The chances of going above the cutoffs are out of order."
        raise ValueError(msg)
    scores: Floats = ((chance - (level[:, None] > CUTOFFS)) ** 2).mean(axis=1)
    return scores


def log_scores(chance: Floats, level: Floats) -> Floats:
    """Return minus the log of each person's predicted answer.

    Low is good. This measure gives rare answers more weight than the
    ranked probability score, so it checks that they do not hide a loss.
    """
    error_of(chance, level)  # refuses impossible predictions
    ones = np.ones((len(level), 1))
    edges = np.hstack([ones, chance, 0 * ones])
    rows, codes = np.arange(len(level)), level.astype(np.int64)
    scores: Floats = -np.log(edges[rows, codes] - edges[rows, codes + 1])
    return scores


def losses(
    terms: Floats, beta: Floats, cutoffs: Floats, level: Floats
) -> Floats:
    """Return each person's ranked probability score under one model."""
    return error_of(chance_above(terms, beta, cutoffs), level)


def refit_cutoffs(
    link: Floats, level: Floats, weight: Floats, start: Floats
) -> Floats:
    """Return the four cutoffs that best fit the answers, slopes fixed.

    ``link`` is each person's linear predictor from the trained model.
    Newton steps from ``start`` maximize the weighted likelihood; each
    answer involves only the cutoffs on either side of it, so the
    second derivatives form a band. Every answer must occur, since a
    cutoff beyond the last one given has no finite value.
    """
    codes = level.astype(np.int64)
    if (np.bincount(codes, weights=weight, minlength=5) <= 0).any():
        msg = "An answer that nobody gave leaves a cutoff undefined."
        raise FitError(msg)
    below, above = codes - 1, codes  # the cutoffs on either side

    def likelihood(cut: Floats) -> tuple[float, Floats, Floats, Floats]:
        edges = np.concatenate([[-np.inf], cut, [np.inf]])
        low = special.expit(link - edges[codes])
        high = special.expit(link - edges[codes + 1])
        return float(weight @ np.log(low - high)), low, high, low - high

    cut = start.astype(float).copy()
    value, low, high, chance = likelihood(cut)
    for _ in range(50):
        s_low, s_high = low * (1 - low), high * (1 - high)
        has_low, has_high = below >= 0, above <= 3
        w = weight / chance
        gradient = np.bincount(
            below[has_low], -(w * s_low)[has_low], minlength=4
        ) + np.bincount(above[has_high], (w * s_high)[has_high], minlength=4)
        w2 = weight / chance**2
        curve_low = (s_low * (1 - 2 * low) * chance - s_low**2) * w2
        curve_high = (-s_high * (1 - 2 * high) * chance - s_high**2) * w2
        hessian = np.diag(
            np.bincount(below[has_low], curve_low[has_low], minlength=4)
            + np.bincount(above[has_high], curve_high[has_high], minlength=4)
        )
        both = has_low & has_high
        cross = np.bincount(
            below[both], (s_low * s_high * w2)[both], minlength=4
        )[:3]
        hessian += np.diag(cross, 1) + np.diag(cross, -1)
        step = np.linalg.solve(hessian, -gradient)
        size = 1.0
        while True:
            trial = cut + size * step
            if (np.diff(trial) > 0).all():
                found = likelihood(trial)
                if found[0] >= value - 1e-12:
                    break
            size /= 2
            if size < 1e-6:
                # Rounding can stop the last step; the rest have failed.
                if float(np.max(np.abs(gradient))) < 1e-6 * weight.sum():
                    return cut
                msg = "The cutoffs stopped improving before they fitted."
                raise FitError(msg)
        cut, (value, low, high, chance) = trial, found
        if float(np.max(np.abs(size * step))) < 1e-8:
            fitted: Floats = cut
            return fitted
    msg = "The cutoffs did not converge in 50 steps."
    raise FitError(msg)


def survey_mean(
    design: Design, values: Floats, include: NDArray[np.bool_] | None = None
) -> tuple[Floats, Floats]:
    """Return the survey means of some columns and their covariance."""
    keep = np.ones(len(values), dtype=bool) if include is None else include
    if not np.isfinite(values[keep]).all():
        msg = "Every included person needs a value."
        raise ValueError(msg)
    weight = np.where(keep, design.weight, 0.0)
    filled = np.where(keep[:, None], values, 0.0)
    mean = weight @ filled / weight.sum()
    strata = design.stratum_of_units()
    totals = np.zeros((len(strata), values.shape[1]))
    np.add.at(
        totals, design.unit, weight[:, None] * (filled - mean) / weight.sum()
    )
    covariance = np.zeros((values.shape[1], values.shape[1]))
    for stratum in np.unique(strata):
        rows = totals[strata == stratum]
        if len(rows) < 2:
            msg = "A stratum has a single sampling unit."
            raise ValueError(msg)
        spread = rows - rows.mean(axis=0)
        covariance += len(rows) / (len(rows) - 1) * spread.T @ spread
    return mean, covariance


def survey_share(
    design: Design, flag: NDArray[np.bool_], among: NDArray[np.bool_]
) -> dict[str, Any]:
    """Return a weighted share with its 95% Korn-Graubard interval.

    The interval is the exact one for the number of people that would
    give the same precision in a simple sample. ``reliable`` follows the
    NCHS rules on how wide an interval may be for a share to be shown.
    """
    people = int(among.sum())
    mean, covariance = survey_mean(design, flag.astype(float)[:, None], among)
    share, variance = float(mean[0]), float(covariance[0, 0])
    worth = float(people)
    if 0 < share < 1 and variance > 0:
        worth = min(worth, share * (1 - share) / variance)
    tail = 1 - ALPHA
    shrink = stats.t.ppf(tail, people - 1) / stats.t.ppf(
        tail, design.degrees_of_freedom()
    )
    size = min(float(people), worth * float(shrink) ** 2)
    yes = share * size
    low = float(stats.beta.ppf(ALPHA, yes, size - yes + 1)) if yes else 0.0
    high = (
        float(stats.beta.ppf(tail, yes + 1, size - yes)) if share < 1 else 1.0
    )
    width = high - low
    narrow = width <= 0.05 or (
        width < 0.30 and width <= 1.3 * min(share, 1 - share)
    )
    return {
        "people": people,
        "share": share,
        "low": low,
        "high": high,
        "reliable": bool(worth >= 30 and narrow),
    }


def limit_of(design: Design) -> float:
    """Return the one-sided 2.5% limit of t for a survey design."""
    return float(stats.t.ppf(1 - ALPHA, design.degrees_of_freedom()))


def share_kept(
    mean: Floats, covariance: Floats, limit: float
) -> tuple[float, float, float] | None:
    """Return the share of the improvement that the score keeps.

    The interval comes from Fieller's method.

    The inputs describe the score's and the challenger's improvement
    over sex and age. The share is missing unless the challenger's
    improvement is above zero beyond the limit.
    """
    top, bottom = mean
    a = bottom**2 - limit**2 * covariance[1, 1]
    if bottom <= 0 or a <= 0:
        return None
    b = top * bottom - limit**2 * covariance[0, 1]
    c = top**2 - limit**2 * covariance[0, 0]
    half = max(0.0, b**2 - a * c) ** 0.5
    return float(top / bottom), float((b - half) / a), float((b + half) / a)


def folds_of(design: Design, rng: np.random.Generator) -> NDArray[np.int64]:
    """Return a fold for every sampling unit.

    The units are dealt out in turn, a stratum at a time and in random
    order, so the units of a stratum go to different folds and the folds
    hold about as many units each.
    """
    strata = design.stratum_of_units()
    fold = np.empty(len(strata), dtype=np.int64)
    turn = int(rng.integers(FOLDS))
    for stratum in rng.permutation(np.unique(strata)):
        units = rng.permutation(np.flatnonzero(strata == stratum))
        fold[units] = (turn + np.arange(len(units))) % FOLDS
        turn += len(units)
    return fold


def train(
    columns: Mapping[str, Floats],
    level: Floats,
    design: Design,
    include: NDArray[np.bool_],
) -> dict[str, Model]:
    """Fit every model to the included people with an answer."""
    fits = {
        name: fit_ordinal(terms, level, design, include)
        for name, terms in columns.items()
    }
    return {name: Model(f.beta, f.thresholds) for name, f in fits.items()}


def held_out_chances(
    columns: Mapping[str, Floats],
    level: Floats,
    design: Design,
    known: NDArray[np.bool_],
    folds: NDArray[np.int64],
) -> dict[str, Floats]:
    """Return predictions from models that never saw the person.

    ``folds`` gives a fold for every sampling unit, and training leaves
    out the whole fold that holds the person's unit. ``NOTHING`` names a
    model that predicts the same shares for everyone.
    """
    fold = folds[design.unit]
    result = {
        name: np.full((len(level), len(CUTOFFS)), np.nan)
        for name in (*columns, NOTHING)
    }
    for k in range(FOLDS):
        fitted, held = known & (fold != k), known & (fold == k)
        for name, model in train(columns, level, design, fitted).items():
            result[name][held] = chance_above(columns[name][held], *model)
        result[NOTHING][held] = np.average(
            level[fitted, None] > CUTOFFS,
            weights=design.weight[fitted],
            axis=0,
        )
    return result


def equal_groups(
    chance: Floats, weight: Floats, include: NDArray[np.bool_]
) -> NDArray[np.int64]:
    """Divide people by predicted chance into groups of equal weight.

    People with the same chance stay together, so the order of the file
    has no say. Everyone outside ``include`` gets -1.
    """
    place = np.unique(chance[include], return_inverse=True)[1]
    total = np.bincount(place, weights=weight[include])
    middle = (np.cumsum(total) - total / 2) / total.sum()
    group = np.full(len(chance), -1)
    number = np.minimum(GROUPS * middle, GROUPS - 1).astype(np.int64)
    group[include] = number[place]
    return group


def calibration(
    chance: Floats,
    level: Floats,
    design: Design,
    include: NDArray[np.bool_],
) -> list[list[dict[str, Any]]]:
    """Compare predicted with reported shares at each cutoff."""
    result = []
    for cutoff in CUTOFFS:
        group = equal_groups(chance[:, cutoff], design.weight, include)
        rows = []
        for g in np.unique(group[include]):
            among = group == g
            reported = survey_share(design, level > cutoff, among)
            rows.append(
                {
                    "predicted": float(
                        np.average(
                            chance[among, cutoff],
                            weights=design.weight[among],
                        )
                    ),
                    **reported,
                }
            )
        result.append(rows)
    return result


def models_as_text(trained: Mapping[str, Model]) -> str:
    """Return the trained models as JSON, without losing a digit."""
    return (
        json.dumps(
            {
                name: {
                    "slopes": model.beta.tolist(),
                    "cutoffs": model.cutoffs.tolist(),
                }
                for name, model in trained.items()
            },
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )


def read_models(
    path: Path, columns: Mapping[str, Floats]
) -> dict[str, Model]:
    """Return stored models, and refuse any that fit other columns."""
    stored: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    if set(stored) != set(columns):
        msg = f"{path.name} holds other models than the plan names."
        raise ValueError(msg)
    found = {
        name: Model(np.array(m["slopes"]), np.array(m["cutoffs"]))
        for name, m in stored.items()
    }
    for name, model in found.items():
        if (
            model.beta.shape != (columns[name].shape[1],)
            or model.cutoffs.shape != CUTOFFS.shape
            or not np.isfinite([*model.beta, *model.cutoffs]).all()
            or (np.diff(model.cutoffs) <= 0).any()
        ):
            msg = f"The stored model {name} is incomplete or out of order."
            raise ValueError(msg)
    return found


def recalibrated(
    terms: Floats,
    model: Model,
    level: Floats,
    design: Design,
    fold: NDArray[np.int64],
) -> Floats:
    """Return each person's error after refitting the cutoffs.

    The cutoffs are refitted on the other folds of the same survey, so
    nobody is scored by cutoffs fitted to their own answer.
    """
    link = terms @ model.beta
    found = np.empty(len(level))
    for k in range(FOLDS):
        train, held = fold != k, fold == k
        cutoffs = refit_cutoffs(
            link[train], level[train], design.weight[train], model.cutoffs
        )
        found[held] = losses(terms[held], model.beta, cutoffs, level[held])
    return found


def gains_of(
    loss: Mapping[str, Floats],
    zero: NDArray[np.bool_],
    design: Design,
    include: NDArray[np.bool_] | None = None,
) -> dict[str, Any]:
    """Return each model's gain over the score, with its t and share."""
    others = [m for m in loss if m != REFERENCE]
    gains = [loss[REFERENCE] - loss[m] for m in others]
    gains.append(np.where(zero, gains[others.index(CHALLENGER)], 0.0))
    mean, covariance = survey_mean(design, np.column_stack(gains), include)
    limit, error = limit_of(design), np.sqrt(np.diag(covariance))
    turn = np.zeros((2, len(mean)))  # the two improvements over sex and age
    turn[:, others.index(NO_HEARING)] = -1
    turn[1, others.index(CHALLENGER)] = 1
    return {
        "gain": dict(zip([*others, "zero scores"], mean, strict=True)),
        "t": dict(zip([*others, "zero scores"], mean / error, strict=True)),
        "kept": share_kept(turn @ mean, turn @ covariance @ turn.T, limit),
    }
