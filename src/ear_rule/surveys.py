"""Turns each of the three NHANES surveys into one table."""

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from ear_rule import checks, hearing
from ear_rule.data_access import read_columns

# 1 always, 2 usually, 3 about half the time, 4 seldom, 5 never.
FRUSTRATION = "AUQ110"
TINNITUS = "AUQ191"  # ringing, roaring or buzzing in the past year
RATING = "AUQ054"  # general hearing, from 1 (excellent) to 6 (deaf)
FIREARMS = "AUQ300"  # ever used firearms
NOISE_OUTSIDE_WORK = "AUQ370"  # ever very loud noise or music off the job
# Race and Hispanic origin (RIDRETH3), with non-Hispanic White, the
# largest group, as the reference.
RACE_GROUPS = {
    1: "mexican_american",
    2: "other_hispanic",
    4: "non_hispanic_black",
    6: "non_hispanic_asian",
    7: "other_or_multiracial",
}
# Education (DMDEDUC2): up to high school is the reference.
SOME_COLLEGE, COLLEGE_GRADUATE = 4, 5
SPANISH = 2  # SIALANG
# The measured causes that the third version of the main test adds.
CONFOUNDERS = (
    "firearms",
    "job_noise",
    "noise_outside_work",
    *RACE_GROUPS.values(),
    "some_college",
    "college_graduate",
    "spanish_interview",
)
INFECTIONS = "AUQ136"  # ever had three or more ear infections
YES, NO = 1, 2
PROXY = 1  # SIAPROXY: someone else answered the interview
OLDEST_AGE = checks.TOP_AGE
VALID_FREQUENCY = (1, 5)  # codes above 5 mean refused or unknown


@dataclass(frozen=True)
class Survey:
    """One NHANES survey and the choices the plan fixes for it."""

    name: str
    demographics: str
    questions: str
    hearing_tests: str
    weight: str
    ages: tuple[int, int]
    # 5 dB above the loudest level recorded at each tone in the survey.
    no_response: hearing.Levels = field(hash=False)
    device: str  # the hearing-device question; 1 means yes
    asked_infections: bool
    age_squared: bool
    job_noise: str = "AUQ330"  # ever worked in loud noise
    depression: str = "DPQ_G"  # the file with the PHQ-9 answers


PILOT = Survey(
    "2011-12",
    "DEMO_G",
    "AUQ_G",
    "AUX_G",
    "WTMEC2YR",
    (20, 69),
    {
        "500": 110.0,
        "1K1": 110.0,
        "2K": 125.0,
        "3K": 125.0,
        "4K": 125.0,
        "6K": 125.0,
        "8K": 115.0,
    },
    "AUQ146",
    True,
    True,
)
YOUNGER = Survey(
    "2015-16",
    "DEMO_I",
    "AUQ_I",
    "AUX_I",
    "WTMEC2YR",
    (20, 69),
    {
        "500": 115.0,
        "1K1": 125.0,
        "2K": 125.0,
        "3K": 125.0,
        "4K": 125.0,
        "6K": 125.0,
        "8K": 115.0,
    },
    "AUQ146",
    True,
    True,
    job_noise="AUQ331",
    depression="DPQ_I",
)
OLDER = Survey(
    "2017-20",
    "P_DEMO",
    "P_AUQ",
    "P_AUX",
    "WTMECPRP",
    (70, 150),
    {
        "500": 110.0,
        "1K1": 110.0,
        "2K": 115.0,
        "3K": 115.0,
        "4K": 115.0,
        "6K": 110.0,
        "8K": 100.0,
    },
    "AUQ147",
    False,
    False,
    depression="P_DPQ",
)
CONFIRMATION = (YOUNGER, OLDER)


@dataclass(frozen=True)
class Files:
    """The checked files of one survey, a row per person each."""

    demographics: pd.DataFrame
    answers: pd.DataFrame
    readings: pd.DataFrame
    mood: pd.DataFrame


def read_files(
    survey: Survey, data: Path, docs: Path, outcomes: tuple[str, ...] = ()
) -> Files:
    """Read the columns the study needs, and outcomes on request."""
    design = [
        survey.weight,
        "SDMVSTRA",
        "SDMVPSU",
        "RIDAGEYR",
        "RIAGENDR",
        "SIAPROXY",
        "RIDRETH3",
        "DMDEDUC2",
        "SIALANG",
    ]
    asked = [
        survey.device,
        TINNITUS,
        *([INFECTIONS] if survey.asked_infections else []),
        RATING,
        FIREARMS,
        survey.job_noise,
        NOISE_OUTSIDE_WORK,
    ]
    return Files(
        read_columns(data / f"{survey.demographics}.xpt", design, docs),
        read_columns(
            data / f"{survey.questions}.xpt", [*asked, *outcomes], docs
        ),
        read_columns(
            data / f"{survey.hearing_tests}.xpt", hearing.column_names(), docs
        ),
        read_columns(
            data / f"{survey.depression}.xpt", checks.DEPRESSION_ITEMS, docs
        ),
    )


def load_survey(
    survey: Survey, data: Path, docs: Path, outcomes: tuple[str, ...] = ()
) -> pd.DataFrame:
    """Return every examined person, with the analysis group marked.

    Examined people outside the group stay in the table, because the
    survey design needs them for a correct variance. The hearing file
    lists everyone due a test, so ``eligible`` counts them and
    ``tested`` marks those whose record holds any entry, which can be
    the code for a level that was not obtained. ``complete`` marks
    those with both ears complete, and ``included`` those of them who
    answered the interview themselves, since another person cannot
    report their frustration. Outcome columns are added only on
    request and pass the plan lock.
    """
    files = read_files(survey, data, docs, outcomes)
    table = checks.add_columns(
        files.demographics, files.answers, survey.questions
    )
    readings = files.readings
    recorded = readings[hearing.column_names()].notna().any(axis=1)
    tests = readings.assign(listed=True, tested=recorded)
    table = checks.add_columns(table, tests, survey.hearing_tests)
    table = checks.add_columns(table, files.mood, survey.depression)
    table[["listed", "tested"]] = table[["listed", "tested"]].eq(True)
    table = table.rename(
        columns={
            survey.weight: "weight",
            "SDMVSTRA": "stratum",
            "SDMVPSU": "unit",
        }
    )
    examined = table["weight"] > 0
    if (table["listed"] & ~examined).any():
        msg = (
            f"{survey.hearing_tests} lists people whom "
            f"{survey.demographics} never examined."
        )
        raise checks.DataCheckError(msg)
    table = table[examined].reset_index(drop=True)
    levels = hearing.thresholds(table, survey.no_response)
    right = hearing.ear_average(levels, "R", hearing.AMA_TONES)
    left = hearing.ear_average(levels, "L", hearing.AMA_TONES)
    high_right, high_left = (
        hearing.ear_average(levels, e, hearing.HIGH_TONES) for e in "RL"
    )
    in_ages = table["RIDAGEYR"].between(*survey.ages)
    eligible = table["listed"] & in_ages
    complete = eligible & right.notna() & left.notna()
    proxy = table["SIAPROXY"].eq(PROXY)
    return pd.DataFrame(
        {
            "respondent": table["SEQN"],
            "weight": table["weight"],
            "stratum": table["stratum"],
            "unit": table["unit"],
            "age": table["RIDAGEYR"],
            "male": table["RIAGENDR"].eq(1).astype(float),
            "better": np.fmin(right, left).where(
                right.notna() & left.notna()
            ),
            "worse": np.fmax(right, left).where(right.notna() & left.notna()),
            "high_better": np.fmin(high_right, high_left).where(
                high_right.notna() & high_left.notna()
            ),
            "high_worse": np.fmax(high_right, high_left).where(
                high_right.notna() & high_left.notna()
            ),
            "tested": table["tested"],
            "eligible": eligible,
            "complete": complete,
            "proxy": proxy,
            "included": complete & ~proxy,
            "device": table[survey.device].eq(YES),
            "device_or_unknown": ~table[survey.device].eq(NO),
            "tinnitus": _yes_no(table[TINNITUS]),
            "infections": _yes_no(table[INFECTIONS])
            if survey.asked_infections
            else np.nan,
            **confounders(table, survey),
            "rating": table[RATING],
            "depression": _phq9(table[list(checks.DEPRESSION_ITEMS)]),
            "missing_retest": hearing.missing_retest(
                table, survey.no_response
            ),
            "wide_gap": hearing.wide_gap(table, survey.no_response),
            **{name: table[name] for name in outcomes},
        }
    )


def confounders(table: pd.DataFrame, survey: Survey) -> dict[str, pd.Series]:
    """Return the measured causes for the main test's third version.

    Unknown and refused answers become gaps. Someone who never worked is
    counted as never having worked in loud noise.
    """
    job = table[survey.job_noise]
    race, school = table["RIDRETH3"], table["DMDEDUC2"]
    known_school = school.between(1, 5)
    return {
        "firearms": _yes_no(table[FIREARMS]),
        "job_noise": job.eq(YES).astype(float).where(job.isin([1, 2, 3])),
        "noise_outside_work": _yes_no(table[NOISE_OUTSIDE_WORK]),
        **{
            name: race.eq(code).astype(float).where(race.notna())
            for code, name in RACE_GROUPS.items()
        },
        "some_college": school.eq(SOME_COLLEGE)
        .astype(float)
        .where(known_school),
        "college_graduate": school.eq(COLLEGE_GRADUATE)
        .astype(float)
        .where(known_school),
        "spanish_interview": table["SIALANG"]
        .eq(SPANISH)
        .astype(float)
        .where(table["SIALANG"].notna()),
    }


def _phq9(items: pd.DataFrame) -> pd.Series:
    """Return the PHQ-9 score, 0 to 27, if every item is answered."""
    score: pd.Series = items.where(items.le(3)).sum(axis=1, skipna=False)
    return score


def _yes_no(answer: pd.Series) -> pd.Series:
    """Return 1 for yes and 0 for no, missing for unknown or refused."""
    return answer.eq(YES).astype(float).where(answer.isin([YES, NO]))


def frustration_level(answer: pd.Series) -> pd.Series:
    """Return frustration from 0 (never) to 4 (always).

    Refused and unknown answers become gaps.
    """
    return (5 - answer).where(answer.between(*VALID_FREQUENCY))
