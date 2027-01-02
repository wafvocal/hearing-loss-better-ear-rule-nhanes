"""Writes a small invented version of the three surveys.

Every person, hearing level and answer is random. The files use the real
column names, codes and respondent ranges, so the whole path from file
to conclusion can be tested without NHANES data. The expected values are
worked out here with separate code, so they check the package.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat

from ear_rule import surveys
from ear_rule.data_files import file_digest
from ear_rule.surveys import Survey

PEOPLE = 2400
FIRST_TONES = ("500", "1K1", "2K", "3K", "4K", "6K", "8K")
RETESTS = ("5C", "1K1", "2K", "3K", "4K", "6K", "8K")
NO_RESPONSE, NOT_OBTAINED = 666.0, 888.0
# The level given to a person who hears nothing, for each tone from 0.5
# to 8 kHz, typed again from the analysis plan.
LOUDEST = {
    "2011-12": [110.0, 110.0, 125.0, 125.0, 125.0, 125.0, 115.0],
    "2015-16": [115.0, 125.0, 125.0, 125.0, 125.0, 125.0, 115.0],
    "2017-20": [110.0, 110.0, 115.0, 115.0, 115.0, 110.0, 100.0],
}
# Log odds of more frequent frustration per dB, from 0 dB upwards.
EFFECT = 0.08


@dataclass(frozen=True)
class Layout:
    """How one invented survey is numbered and whom it tests."""

    first_person: int
    first_stratum: int
    strata: int
    youngest_tested: int
    oldest_tested: int
    children_tested: bool = False


LAYOUTS = {
    surveys.PILOT: Layout(62161, 90, 14, 20, 69),
    surveys.YOUNGER: Layout(83732, 119, 15, 20, 69),
    surveys.OLDER: Layout(109263, 149, 24, 70, 80, children_tested=True),
}


@dataclass(frozen=True)
class Truth:
    """What a correct loader must find in one invented survey."""

    respondents: list[float]  # examined people, in file order
    tested: int  # people in the age range with at least one level on record
    # Tested in the age range, both ears complete, answered themselves.
    in_group: list[bool]
    better: list[float]
    worse: list[float]
    frustration: list[float]  # 0 never to 4 always, for the analysis group

    @property
    def score_zero(self) -> int:
        """Count people in the group with both ears at 25 dB or less."""
        return sum(
            w <= 25
            for w, kept in zip(self.worse, self.in_group, strict=True)
            if kept
        )


def _write(table: pd.DataFrame, path: Path) -> None:
    pyreadstat.write_xport(
        table, str(path), file_format_version=5, table_name="INVENTED"
    )


def write_survey(survey: Survey, folder: Path, seed: int) -> Truth:
    """Write the files of one survey and return what they contain."""
    rng = np.random.default_rng(seed)
    layout = LAYOUTS[survey]
    person = layout.first_person + np.arange(PEOPLE, dtype=float)
    low, high = layout.youngest_tested, layout.oldest_tested
    age = np.where(
        rng.random(PEOPLE) < 0.7, rng.integers(low, high + 1, PEOPLE), 0.0
    )
    age = np.where(age == 0, rng.integers(0, 81, PEOPLE), age).astype(float)
    examined = rng.random(PEOPLE) < 0.95
    weight = np.where(examined, rng.uniform(5e3, 2e5, PEOPLE).round(2), 0.0)

    usual = rng.normal(5, 7, PEOPLE) + 0.35 * np.clip(age - 20, 0, None)
    ear = usual[:, None] + rng.normal(0, 8, (PEOPLE, 2))
    level = (
        ear[:, None, :]
        + rng.normal(0, 5, (PEOPLE, 7, 2))
        + np.linspace(0, 10, 7)[:, None]
    )
    first = np.clip(5 * np.round(level / 5), -10, 110)
    again = np.clip(
        first - rng.choice([0.0, 5.0, 10.0], first.shape), -10, 110
    )
    gap = first - first[:, :, ::-1]
    called = gap >= np.array([25, 25, 40, 40, 40, 40, 40])[:, None]
    again = np.where(called & (rng.random(first.shape) < 0.55), again, np.nan)
    chance = rng.random(first.shape)
    first = np.where(
        chance < 0.004,
        NOT_OBTAINED,
        np.where(chance > 0.998, NO_RESPONSE, first),
    )
    untested_ear = rng.random((PEOPLE, 2)) < 0.03
    first = np.where(untested_ear[:, None, :], np.nan, first)
    again = np.where(untested_ear[:, None, :], np.nan, again)
    # Due a test that was never done, as in the real files.
    blank = rng.random(PEOPLE) < 0.1
    first[blank] = again[blank] = np.nan
    due = examined & (age >= low) & (age <= high)
    # The 2017-20 hearing file also lists ages 6 to 19.
    child = (age >= 6) & (age <= 19) & layout.children_tested
    listed = due | (examined & child)
    tested = due & ~np.isnan(first).all(axis=(1, 2))

    final = np.where(np.isnan(again), first, again)
    final = np.where(final == NOT_OBTAINED, np.nan, final)
    final = np.where(
        final == NO_RESPONSE,
        np.array(LOUDEST[survey.name])[None, :, None],
        final,
    )
    average = final[:, :4, :].sum(axis=1) / 4
    complete = tested & ~np.isnan(average).any(axis=1)
    # Every 40th person had someone else answer the interview.
    proxy = np.arange(PEOPLE) % 40 == 3
    kept = complete & ~proxy

    latent = EFFECT * np.clip(usual, 0, None) + rng.logistic(size=PEOPLE)
    frustration = np.digitize(latent, [2.5, 4.0, 5.0, 6.0]).astype(float)
    asked = age >= 20

    def answer(yes: float) -> np.ndarray:
        value = rng.choice(
            [1.0, 2.0, 9.0], PEOPLE, p=[yes, 0.995 - yes, 0.005]
        )
        return np.where(asked, value, np.nan)

    _write(
        pd.DataFrame(
            {
                "SEQN": person,
                "RIDSTATR": 1.0 + examined,
                survey.weight: weight,
                "SDMVSTRA": layout.first_stratum
                + np.arange(PEOPLE) % layout.strata,
                "SDMVPSU": 1.0 + np.arange(PEOPLE) // layout.strata % 2,
                "RIDAGEYR": age,
                "RIAGENDR": rng.integers(1, 3, PEOPLE).astype(float),
                "SIAPROXY": np.where(np.arange(PEOPLE) % 40 == 3, 1.0, 2.0),
                "RIDRETH3": rng.choice(
                    [1.0, 2.0, 3.0, 4.0, 6.0, 7.0], PEOPLE
                ),
                "DMDEDUC2": rng.choice(
                    [1.0, 2.0, 3.0, 4.0, 5.0, 9.0], PEOPLE
                ),
                "SIALANG": rng.choice([1.0, 2.0], PEOPLE, p=[0.9, 0.1]),
            }
        ),
        folder / f"{survey.demographics}.xpt",
    )
    questions = {
        "SEQN": person,
        survey.device: answer(0.03),
        # Every 50th tinnitus answer is "don't know".
        "AUQ191": np.where(np.arange(PEOPLE) % 50 == 7, 9.0, answer(0.15)),
        "AUQ054": rng.choice([1.0, 2.0, 3.0, 4.0, 99.0], PEOPLE),
        "AUQ300": answer(0.3),
        survey.job_noise: rng.choice([1.0, 2.0, 3.0], PEOPLE),
        "AUQ370": answer(0.2),
    }
    if survey.asked_infections:
        questions["AUQ136"] = answer(0.2)
    questions["AUQ110"] = np.where(asked, 5 - frustration, np.nan)
    _write(
        pd.DataFrame(questions)[age >= 1], folder / f"{survey.questions}.xpt"
    )
    readings = {
        f"{stem}{tone}{side}": values[:, i, j]
        for stem, tones, values in (
            ("AUXU", FIRST_TONES, first),
            ("AUXR", RETESTS, again),
        )
        for i, tone in enumerate(tones)
        for j, side in enumerate("RL")
    }
    _write(
        pd.DataFrame({"SEQN": person, **readings})[listed],
        folder / f"{survey.hearing_tests}.xpt",
    )
    items = rng.choice(
        [0.0, 1.0, 2.0, 3.0, 9.0], (PEOPLE, 9), p=[0.6, 0.2, 0.1, 0.09, 0.01]
    )
    _write(
        pd.DataFrame(
            {"SEQN": person}
            | {f"DPQ0{i + 1}0": items[:, i] for i in range(9)}
        )[examined],
        folder / f"{survey.depression}.xpt",
    )
    return Truth(
        person[examined].tolist(),
        int(tested.sum()),
        kept[examined].tolist(),
        average.min(axis=1)[examined].tolist(),
        average.max(axis=1)[examined].tolist(),
        np.where(kept, frustration, np.nan)[examined].tolist(),
    )


def write_project(root: Path) -> dict[str, Truth]:
    """Write three surveys, their checksums and a draft plan."""
    folder, docs = root / "data" / "nhanes", root / "docs"
    folder.mkdir(parents=True)
    docs.mkdir()
    truths = {
        survey.name: write_survey(survey, folder, seed)
        for seed, survey in enumerate(LAYOUTS)
    }
    entries = {
        p.name: {"sha256": file_digest(p)}
        for p in sorted(folder.glob("*.xpt"))
    }
    (docs / "data_files.json").write_text(
        json.dumps({"files": entries}), encoding="utf-8"
    )
    (docs / "ANALYSIS_PLAN.md").write_text(
        "invented plan\n", encoding="utf-8"
    )
    return truths
