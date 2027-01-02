"""Invents answers to learn how often each conclusion is reached.

Hearing levels, weights and the survey design come from the two
confirmation surveys. Answers are drawn from a model fitted to the
2011-12 pilot, with the worse-ear share set by hand. The closed answers
play no part.
"""

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from ear_rule import ear_weight
from ear_rule.hearing import LOW_FENCE, impairment
from ear_rule.ordinal import Floats, fit_ordinal
from ear_rule.starting_level import high_tone_curves

UNIT_SPREAD = 0.2  # assumed spread of the sampling-unit effect, in log odds
OLDEST_PILOT_AGE = 69.0  # ages above this take the pilot's effect at 69

Curve = Callable[[Floats, Floats, float], list[Floats]]


def _start(level: float) -> Curve:
    return lambda b, w, s: [
        ((1 - s) * np.maximum(b - level, 0) + s * np.maximum(w - level, 0))
        / 10
    ]


def _score(
    better: Floats, worse: Floats, share: float, start: float = LOW_FENCE
) -> Floats:
    return (
        (1 - share) * impairment(better, start)
        + share * impairment(worse, start)
    ) / 10


def _score_and_rise(
    better: Floats, worse: Floats, share: float
) -> list[Floats]:
    """Return the score curve and a rise from 10 to 25 dB.

    The AMA score is zero over that range.
    """
    rise = [np.clip(ear, 10.0, LOW_FENCE) - 10 for ear in (better, worse)]
    line = ((1 - share) * rise[0] + share * rise[1]) / 10
    return [*ear_weight.score_curve(better, worse, share), line]


# How frustration may rise with hearing loss. Every shape keeps the ears
# at the chosen share.
SHAPES: dict[str, Curve] = {
    "straight line": lambda b, w, s: [_score(b, w, s)],
    "square root": lambda b, w, s: [np.sqrt(_score(b, w, s))],
    "score curve": ear_weight.score_curve,
    "ear curve": ear_weight.ear_curve,
    "plain dB": _start(-20.0),
    "starts at 15 dB": _start(15.0),
    "starts at 35 dB": _start(35.0),
    "straight line from 15 dB": lambda b, w, s: [_score(b, w, s, 15.0)],
    "score curve from 15 dB": lambda b, w, s: ear_weight.score_curve(
        b, w, s, 15.0
    ),
    "score curve and a rise from 10 dB": _score_and_rise,
}
# The shapes used to check the ear-weight test.
EAR_WEIGHT_SHAPES = tuple(SHAPES)[:7]


@dataclass(frozen=True)
class World:
    """One set of assumptions about how frustration arises."""

    shape: str
    share: float
    # Tinnitus adds frustration, as much as in the pilot.
    tinnitus: bool = False
    # The effect differs by cutoff of the scale, as in the pilot.
    by_cutoff: bool = False
    # Hearing at 4 to 8 kHz adds frustration, as much as in the pilot.
    high_tones: bool = False
    # Size of every hearing effect, as a multiple of the pilot's.
    strength: float = 1.0
    # How hearing at 4 to 8 kHz acts: through the bends of the adjusted
    # model ("bands"), through the square of the worse ear's level
    # ("square"), or more strongly with age ("grows with age"). The last
    # two test an adjustment of the wrong form.
    high_tone_form: str = "bands"


def hearing_columns(table: pd.DataFrame, world: World) -> list[Floats]:
    """Return the hearing columns, which come last in a model."""
    ears = table["better"].to_numpy(float), table["worse"].to_numpy(float)
    return [
        *SHAPES[world.shape](*ears, world.share),
        *high_tones(table, world),
    ]


def high_tones(table: pd.DataFrame, world: World) -> list[Floats]:
    """Return the 4 to 8 kHz columns of a world, if it has them.

    The few people without a level there are given 0 dB.
    """
    if not world.high_tones:
        return []
    filled = table.fillna(0)
    curves = list(high_tone_curves(filled).T)
    if world.high_tone_form == "bands":
        return curves
    if world.high_tone_form == "square":
        worse = filled["high_worse"].to_numpy(float) / 10
        return [filled["high_better"].to_numpy(float) / 10, worse, worse**2]
    if world.high_tone_form == "grows with age":
        decades = (filled["age"].to_numpy(float) - 45) / 10
        return [*curves, *(c * decades for c in curves)]
    msg = f"Unknown form of the high-tone effect: {world.high_tone_form}."
    raise ValueError(msg)


def model_columns(table: pd.DataFrame, world: World) -> Floats:
    """Return the model columns of a world.

    They are sex, age, tinnitus if the world has it, and hearing.
    """
    decades = (
        np.minimum(table["age"].to_numpy(float), OLDEST_PILOT_AGE) - 45
    ) / 10
    # The few people with an unknown tinnitus answer are simulated as
    # having none.
    extra = (
        [table["tinnitus"].fillna(0).to_numpy(float)]
        if world.tinnitus
        else []
    )
    male = table["male"].to_numpy(float)
    columns: Floats = np.column_stack(
        [male, decades, decades**2, *extra, *hearing_columns(table, world)]
    )
    return columns


def log_odds(
    world: World, pilot: ear_weight.Group, level: Floats, table: pd.DataFrame
) -> Floats:
    """Return the log odds of exceeding each cutoff, in columns."""
    include = pilot.table["included"].to_numpy(bool)
    x, target = model_columns(pilot.table, world), model_columns(table, world)
    hearing = x.shape[1] - len(hearing_columns(table.iloc[:1], world))
    usual = x[include, hearing:].mean(axis=0)
    target[:, hearing:] = usual + world.strength * (
        target[:, hearing:] - usual
    )
    cutoffs = np.unique(level[np.isfinite(level)])[:-1]
    if not world.by_cutoff:
        fit = fit_ordinal(x, level, pilot.design, include)
        parallel: Floats = (target @ fit.beta)[:, None] - fit.thresholds[
            None, :
        ]
        return parallel
    columns = []
    for cutoff in cutoffs:
        above = np.where(
            np.isfinite(level), (level > cutoff).astype(float), np.nan
        )
        fit = fit_ordinal(x, above, pilot.design, include)
        columns.append(target @ fit.beta - fit.thresholds[0])
    ordered: Floats = np.minimum.accumulate(np.column_stack(columns), axis=1)
    return ordered


def draw(odds: Floats, unit: Floats, rng: np.random.Generator) -> Floats:
    """Return one invented answer per person.

    People in the same sampling unit share part of their answer.
    """
    shift = rng.normal(0, UNIT_SPREAD, int(np.max(unit)) + 1)[
        unit.astype(int)
    ]
    threshold = rng.logistic(size=len(odds))
    level: Floats = (
        (odds + shift[:, None] > threshold[:, None]).sum(axis=1).astype(float)
    )
    return level


# Each argument is one input of the simulation.
def run_world(  # noqa: PLR0913, PLR0917
    world: World,
    pilot: ear_weight.Group,
    pilot_level: Floats,
    groups: Sequence[ear_weight.Group],
    runs: int,
    seed: int | Sequence[int],
) -> dict[str, int]:
    """Count how often each test passes and each conclusion occurs."""
    rng = np.random.default_rng(seed)
    odds = [log_odds(world, pilot, pilot_level, g.table) for g in groups]
    count: Counter[str] = Counter()
    for _ in range(runs):
        levels = [
            draw(o, g.design.unit.astype(float), rng)
            for o, g in zip(odds, groups, strict=True)
        ]
        found = ear_weight.evaluate(groups, levels)
        count[ear_weight.conclude(found).value] += 1
        for name in ("everyone", "with_tinnitus", "without_devices", "score"):
            count[f"test: {name}"] += getattr(found, name).above
        count["test: score below"] += found.score.below
    return dict(count)
