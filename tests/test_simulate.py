"""Invented answers must follow the world they are drawn from."""

import numpy as np
import pytest

from ear_rule import simulate as s
from ear_rule.surveys import OLDER
from test_ear_weight import answers, group


@pytest.mark.parametrize("shape", list(s.SHAPES))
def test_every_shape_gives_the_better_ear_five_times_the_effect(
    shape: str,
) -> None:
    """At the rule's share, the better ear counts five times as much."""
    if shape == "square root" or shape.startswith("score curve"):
        pytest.skip(
            "these shapes curve the two-ear score, so the ratio "
            "holds for slopes only"
        )
    low, high = np.array([40.0]), np.array([41.0])
    base = s.SHAPES[shape](low, low, 1 / 6)
    better = np.subtract(s.SHAPES[shape](high, low, 1 / 6), base).sum()
    worse = np.subtract(s.SHAPES[shape](low, high, 1 / 6), base).sum()
    assert better / worse == pytest.approx(5.0)


@pytest.mark.parametrize("by_cutoff", [False, True])
def test_drawn_answers_match_the_modelled_shares(by_cutoff: bool) -> None:
    pilot = group(1, people=4000)
    level = answers(pilot, 1 / 6, 2)
    world = s.World(
        "straight line", 1 / 6, tinnitus=True, by_cutoff=by_cutoff
    )
    odds = s.log_odds(world, pilot, level, pilot.table)
    assert (np.diff(odds, axis=1) <= 0).all()
    rng = np.random.default_rng(0)
    drawn = np.mean(
        [
            s.draw(odds, pilot.design.unit.astype(float), rng) > 0
            for _ in range(20)
        ]
    )
    assert drawn == pytest.approx((level > 0).mean(), abs=0.03)


def test_a_world_reaches_one_conclusion_per_run() -> None:
    groups = [group(3, people=2500), group(4, OLDER, people=2500)]
    pilot = group(5, people=2500)
    world = s.World("straight line", 0.9)
    counts = s.run_world(world, pilot, answers(pilot, 0.5, 6), groups, 5, 7)
    assert sum(v for k, v in counts.items() if not k.startswith("test:")) == 5
    assert counts["test: score"] >= 4
