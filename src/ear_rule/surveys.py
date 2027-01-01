"""What differs between the three NHANES surveys, and how each becomes one analysis table."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ear_rule import hearing
from ear_rule.data_access import read_columns

FRUSTRATION = "AUQ110"  # 1 always, 2 usually, 3 about half the time, 4 seldom, 5 never
TINNITUS = "AUQ191"  # ringing, roaring or buzzing in the past year
INFECTIONS = "AUQ136"  # ever had three or more ear infections
YES, NO = 1, 2
OLDEST_AGE = 80  # recorded for everyone aged 80 or over
VALID_FREQUENCY = (1, 5)  # codes above 5 mean refused or unknown


@dataclass(frozen=True)
class Survey:
    """One NHANES survey and the choices the analysis plan fixes for it."""

    name: str
    demographics: str
    questions: str
    hearing_tests: str
    weight: str
    ages: tuple[int, int]
    no_response: float  # 5 dB above the highest level recorded in the survey
    device: str  # the hearing-device question; 1 means yes
    asked_infections: bool
    age_squared: bool


PILOT = Survey(
    "2011-12", "DEMO_G", "AUQ_G", "AUX_G", "WTMEC2YR", (20, 69), 125.0, "AUQ146", True, True
)
YOUNGER = Survey(
    "2015-16", "DEMO_I", "AUQ_I", "AUX_I", "WTMEC2YR", (20, 69), 125.0, "AUQ146", True, True
)
OLDER = Survey(
    "2017-20", "P_DEMO", "P_AUQ", "P_AUX", "WTMECPRP", (70, 150), 115.0, "AUQ147", False, False
)
CONFIRMATION = (YOUNGER, OLDER)


def load_survey(
    survey: Survey, data: Path, docs: Path, outcomes: tuple[str, ...] = ()
) -> pd.DataFrame:
    """Return every examined person, with ``included`` marking the analysis group.

    Examined people outside the group stay in the table, because the survey design needs them for
    a correct variance. Outcome columns are added only on request and pass the plan lock.
    """
    design = [survey.weight, "SDMVSTRA", "SDMVPSU", "RIDAGEYR", "RIAGENDR"]
    table = read_columns(data / f"{survey.demographics}.xpt", design, docs)
    table = table[table[survey.weight] > 0].rename(
        columns={survey.weight: "weight", "SDMVSTRA": "stratum", "SDMVPSU": "unit"}
    )
    asked = [survey.device, TINNITUS, *([INFECTIONS] if survey.asked_infections else [])]
    answers = read_columns(data / f"{survey.questions}.xpt", [*asked, *outcomes], docs)
    readings = read_columns(data / f"{survey.hearing_tests}.xpt", hearing.column_names(), docs)
    readings["tested"] = True
    table = table.merge(answers, on="SEQN", how="left").merge(readings, on="SEQN", how="left")
    levels = hearing.thresholds(table, survey.no_response)
    right = hearing.ear_average(levels, "R", hearing.AMA_TONES)
    left = hearing.ear_average(levels, "L", hearing.AMA_TONES)
    high_right, high_left = (hearing.ear_average(levels, e, hearing.HIGH_TONES) for e in "RL")
    in_ages = table["RIDAGEYR"].between(*survey.ages)
    eligible = table["tested"].eq(True) & in_ages
    return pd.DataFrame(
        {
            "respondent": table["SEQN"],
            "weight": table["weight"],
            "stratum": table["stratum"],
            "unit": table["unit"],
            "age": table["RIDAGEYR"],
            "male": table["RIAGENDR"].eq(1).astype(float),
            "better": np.fmin(right, left).where(right.notna() & left.notna()),
            "worse": np.fmax(right, left).where(right.notna() & left.notna()),
            "high_better": np.fmin(high_right, high_left).where(
                high_right.notna() & high_left.notna()
            ),
            "high_worse": np.fmax(high_right, high_left).where(
                high_right.notna() & high_left.notna()
            ),
            "eligible": eligible,
            "included": eligible & right.notna() & left.notna(),
            "device": table[survey.device].eq(YES),
            "device_or_unknown": ~table[survey.device].eq(NO),
            "tinnitus": _yes_no(table[TINNITUS]),
            "infections": _yes_no(table[INFECTIONS]) if survey.asked_infections else np.nan,
            "missing_retest": hearing.missing_retest(table, survey.no_response),
            "wide_gap": hearing.wide_gap(table, survey.no_response),
            **{name: table[name] for name in outcomes},
        }
    )


def _yes_no(answer: pd.Series) -> pd.Series:
    """Return 1 for yes and 0 for no, missing for unknown or refused."""
    return answer.eq(YES).astype(float).where(answer.isin([YES, NO]))


def frustration_level(answer: pd.Series) -> pd.Series:
    """Return frustration from 0 (never) to 4 (always), missing for unknown or refused."""
    return (5 - answer).where(answer.between(*VALID_FREQUENCY))
