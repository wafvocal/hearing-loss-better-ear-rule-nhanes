"""Hand-worked checks of the hearing scores."""

import numpy as np
import pandas as pd
import pytest

from ear_rule import hearing as h


def person(right: float, left: float, **changes: float) -> pd.DataFrame:
    """One hearing test with equal first readings and no retests."""
    row = dict.fromkeys(h.column_names(), np.nan)
    row |= {
        f"AUXU{t}{ear}": v
        for t in h.RETEST_NAMES
        for ear, v in (("R", right), ("L", left))
    }
    return pd.DataFrame([row | changes])


@pytest.mark.parametrize(
    ("better", "worse", "expected"),
    [
        (20, 65, 10.0),
        (25, 25, 0.0),
        (45, 45, 30.0),
        (35, 55, 20.0),
        (120, 120, 100.0),
    ],
)
def test_ama_score_matches_hand_calculation(
    better: float, worse: float, expected: float
) -> None:
    score = h.ama_score(
        h.impairment(np.array([better])), h.impairment(np.array([worse]))
    )
    assert score[0] == pytest.approx(expected)


def test_retest_replaces_the_first_reading() -> None:
    levels = h.thresholds(person(40, 10, AUXR5CR=55), h.at_every_tone(125))
    assert levels.loc[0, "500R"] == 55
    assert levels.loc[0, "2KR"] == 40


def test_codes_become_the_limit_or_missing() -> None:
    levels = h.thresholds(person(666, 10, AUXU2KL=888), h.at_every_tone(115))
    assert levels.loc[0, "500R"] == 115
    assert np.isnan(levels.loc[0, "2KL"])


def test_an_unusable_retest_keeps_the_first_reading() -> None:
    assert (
        h.thresholds(person(40, 10, AUXR2KR=888), h.at_every_tone(125)).loc[
            0, "2KR"
        ]
        == 40
    )


def test_average_needs_every_tone() -> None:
    levels = h.thresholds(
        person(40, 10, AUXU3KL=np.nan), h.at_every_tone(125)
    )
    assert h.ear_average(levels, "R", h.AMA_TONES)[0] == 40
    assert np.isnan(h.ear_average(levels, "L", h.AMA_TONES)[0])


@pytest.mark.parametrize(
    ("right", "retests", "expected"),
    [
        (30, {}, False),
        (35, {}, True),
        (35, {"AUXR5CR": 35, "AUXR1K1R": 35}, False),
        (50, {"AUXR5CR": 50, "AUXR1K1R": 50}, True),
    ],
)
def test_missing_retest_follows_the_nhanes_rule(
    right: float, retests: dict[str, float], expected: bool
) -> None:
    assert (
        h.missing_retest(person(right, 10, **retests), h.at_every_tone(125))[
            0
        ]
        == expected
    )


def test_wide_gap_starts_at_50_db() -> None:
    assert not h.wide_gap(person(59, 10), h.at_every_tone(125))[0]
    assert h.wide_gap(person(10, 60), h.at_every_tone(125))[0]
