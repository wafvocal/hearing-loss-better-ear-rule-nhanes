"""Turns hearing-test readings into ear averages and AMA scores."""

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd
from numpy.typing import NDArray

Floats = NDArray[np.float64]
# A level in dB for each tone, named as in RETEST_NAMES.
Levels = Mapping[str, float]

# First reading and retest column stems for each tone. NHANES names the
# 500 Hz retest "5C".
RETEST_NAMES: Mapping[str, str] = {
    "500": "5C",
    "1K1": "1K1",
    "2K": "2K",
    "3K": "3K",
    "4K": "4K",
    "6K": "6K",
    "8K": "8K",
}
# 0.5, 1, 2 and 3 kHz, the tones the formula averages.
AMA_TONES = ("500", "1K1", "2K", "3K")
# 4, 6 and 8 kHz, which the formula leaves out.
HIGH_TONES = ("4K", "6K", "8K")
NO_RESPONSE_CODE = 666  # the person heard nothing at the loudest tone
NOT_OBTAINED_CODE = 888
LOW_FENCE = 25.0  # dB at which the formula starts counting impairment
SLOPE = 1.5  # percentage points of impairment per dB above the low fence
BETTER_EAR_WEIGHT = 5.0
# Gap in dB between the ears at which the better ear may hear the tone.
CROSS_HEARING_GAP = 50.0
# NHANES retest rule; 40 dB for every other tone.
RETEST_GAP = {"500": 25.0, "1K1": 25.0}
DEFAULT_RETEST_GAP = 40.0


def at_every_tone(level: float) -> dict[str, float]:
    """Return the same level for every tone."""
    return dict.fromkeys(RETEST_NAMES, level)


def column_names(tones: Sequence[str] = tuple(RETEST_NAMES)) -> list[str]:
    """Return the first-reading and retest columns for both ears."""
    first = [f"AUXU{t}{ear}" for t in tones for ear in "RL"]
    return first + [
        f"AUXR{RETEST_NAMES[t]}{ear}" for t in tones for ear in "RL"
    ]


def _clean(reading: pd.Series, no_response: float) -> pd.Series:
    return reading.mask(reading == NOT_OBTAINED_CODE).mask(
        reading == NO_RESPONSE_CODE, no_response
    )


def thresholds(readings: pd.DataFrame, no_response: Levels) -> pd.DataFrame:
    """Return one level per tone and ear, from the retest if any."""
    levels = {}
    for tone, retest in RETEST_NAMES.items():
        for ear in "RL":
            first = _clean(readings[f"AUXU{tone}{ear}"], no_response[tone])
            again = _clean(readings[f"AUXR{retest}{ear}"], no_response[tone])
            levels[tone + ear] = again.where(again.notna(), first)
    return pd.DataFrame(levels)


def ear_average(
    levels: pd.DataFrame, ear: str, tones: Sequence[str]
) -> pd.Series:
    """Return the mean level of one ear, if every tone has a level."""
    return levels[[tone + ear for tone in tones]].mean(axis=1, skipna=False)


def retests(
    readings: pd.DataFrame, no_response: Levels
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return which retests were required and which of them are absent.

    Each table has one column per tone and ear. The survey required a
    retest of the worse ear when the first readings of the two ears
    differed by a set amount.
    """
    required, absent = {}, {}
    for tone in AMA_TONES:
        right = _clean(readings[f"AUXU{tone}R"], no_response[tone])
        left = _clean(readings[f"AUXU{tone}L"], no_response[tone])
        limit = RETEST_GAP.get(tone, DEFAULT_RETEST_GAP)
        for ear, gap in (("R", right - left), ("L", left - right)):
            again = _clean(
                readings[f"AUXR{RETEST_NAMES[tone]}{ear}"], no_response[tone]
            )
            required[tone + ear] = gap >= limit
            absent[tone + ear] = required[tone + ear] & again.isna()
    return pd.DataFrame(required), pd.DataFrame(absent)


def missing_retest(readings: pd.DataFrame, no_response: Levels) -> pd.Series:
    """Return True for people who lack a required retest."""
    return retests(readings, no_response)[1].any(axis=1)


def wide_gap(readings: pd.DataFrame, no_response: Levels) -> pd.Series:
    """Return True where the ears differ by 50 dB or more.

    Any of the four tones of the formula counts. The comparison uses the
    first readings, which also decide who is sent for a retest.
    """
    wide = pd.Series(False, index=readings.index)
    for tone in AMA_TONES:
        right = _clean(readings[f"AUXU{tone}R"], no_response[tone])
        left = _clean(readings[f"AUXU{tone}L"], no_response[tone])
        wide |= (right - left).abs() >= CROSS_HEARING_GAP
    return wide


def impairment(
    level: pd.Series | Floats, low_fence: float = LOW_FENCE
) -> Floats:
    """Return the AMA impairment of one ear, from 0 to 100 percent."""
    values = np.asarray(level, dtype=float)
    percent: Floats = np.clip(SLOPE * (values - low_fence), 0.0, 100.0)
    return percent


def ama_score(better: Floats, worse: Floats) -> Floats:
    """Return the two-ear AMA score in percent from two ear scores."""
    return (BETTER_EAR_WEIGHT * better + worse) / (BETTER_EAR_WEIGHT + 1.0)
