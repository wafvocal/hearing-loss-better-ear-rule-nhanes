"""Runs the main test on pilot answers and on invented ones.

Writes results/starting_level.json. Each world is run the same number of
times, and every run ends in one conclusion per survey, including a
failed fit.
"""

import os

# One thread each, so parallel runs neither compete nor vary.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from typing import Any

import numpy as np
from numpy.typing import NDArray

from check_prediction_design import limit_of, survey_mean
from ear_rule import ear_weight, starting_level, surveys
from ear_rule.ear_weight import Estimate
from ear_rule.hearing import impairment
from ear_rule.ordinal import Floats, fit_ordinal
from ear_rule.runs import WORKERS
from ear_rule.simulate import World, draw, log_odds
from ear_rule.starting_level import hearing_effect, scores_zero
from ear_rule.surveys import CONFOUNDERS
from run_simulations import RULE, prepare, save_runs

MATCHED = World(
    "score curve and a rise from 10 dB", RULE, tinnitus=True, high_tones=True
)
HIGH_TONES_ONLY = World("score curve", RULE, tinnitus=True, high_tones=True)


@dataclass(frozen=True)
class RecordedError:
    """Random error in what the survey recorded."""

    # Spread in dB added to each ear's level at 4 to 8 kHz.
    high_tone_error: float = 0.0
    # Share of tinnitus answers turned into their opposite.
    tinnitus_error: float = 0.0


EXACT = RecordedError()
# Each world with the error in its recorded answers. The formula's tones
# have an effect below 25 dB in the fourth to the ninth. New settings go
# last, because the position sets the seed.
SETTINGS: tuple[tuple[World, RecordedError], ...] = (
    (World("score curve", RULE, tinnitus=True), EXACT),
    (World("starts at 35 dB", RULE, tinnitus=True), EXACT),
    (HIGH_TONES_ONLY, EXACT),
    (World("score curve from 15 dB", RULE, tinnitus=True), EXACT),
    (World("ear curve", RULE, tinnitus=True), EXACT),
    (World("ear curve", RULE, tinnitus=True, high_tones=True), EXACT),
    (
        World(
            "ear curve", RULE, tinnitus=True, high_tones=True, by_cutoff=True
        ),
        EXACT,
    ),
    # The next world gives invented pilots like the real one.
    (MATCHED, EXACT),
    (replace(MATCHED, strength=0.5), EXACT),
    (HIGH_TONES_ONLY, RecordedError(high_tone_error=5.0)),
    # Nothing about hearing or tinnitus raises frustration.
    (World("score curve", RULE, strength=0.0), EXACT),
    (HIGH_TONES_ONLY, RecordedError(high_tone_error=8.0)),
    (
        HIGH_TONES_ONLY,
        RecordedError(high_tone_error=5.0, tinnitus_error=0.2),
    ),
    (replace(HIGH_TONES_ONLY, by_cutoff=True), EXACT),
    # High tones act through a form the adjusted model lacks.
    (replace(HIGH_TONES_ONLY, high_tone_form="square"), EXACT),
    (replace(HIGH_TONES_ONLY, high_tone_form="grows with age"), EXACT),
)
WORLDS = tuple(world for world, _ in SETTINGS)
Flags = NDArray[np.bool_]
BLOCK, FIRST_SEED = 50, 60_000
BANDS = ((-20, 10), (10, 15), (15, 20), (20, 25))


def with_error(
    group: ear_weight.Group, index: int, rng: np.random.Generator
) -> ear_weight.Group:
    """Return the survey, with random error if the setting has it."""
    error, table = SETTINGS[index][1], group.table
    noisy = {}
    if error.high_tone_error:
        for ear in ("high_better", "high_worse"):
            noisy[ear] = table[ear] + rng.normal(
                0, error.high_tone_error, len(table)
            )
    if error.tinnitus_error:
        wrong = rng.random(len(table)) < error.tinnitus_error
        answer = table["tinnitus"].astype(float)
        noisy["tinnitus"] = answer.where(~wrong, 1 - answer)
    return replace(group, table=group.table.assign(**noisy))


def block(task: tuple[int, int]) -> tuple[int, list[dict[str, float]]]:
    """Run one block of a world and count each survey's conclusions."""
    index, part = task
    pilot, level, groups = prepare()
    rng = np.random.default_rng([FIRST_SEED, index, part])
    counts = []
    for group in groups:
        odds = log_odds(WORLDS[index], pilot, level, group.table)
        count: dict[str, float] = defaultdict(float)
        for _ in range(BLOCK):
            answers = draw(odds, group.design.unit.astype(float), rng)
            found = starting_level.evaluate(
                with_error(group, index, rng), answers
            )
            count[found.conclusion.value] += 1
            for name in ("main", "adjusted"):
                estimate: Estimate | None = getattr(found, name)
                count[f"{name} above"] += (
                    estimate is not None and estimate.above
                )
                count[f"{name} below"] += (
                    estimate is not None and estimate.below
                )
                count[f"{name} fitted"] += estimate is not None
                count[f"{name} failed to fit"] += estimate is None
                count[f"{name} total"] += (
                    0.0 if estimate is None else estimate.value
                )
            # Part of "before adjustment only", counted apart as well.
            count["main passes, adjusted failed to fit"] += (
                found.main is not None
                and found.main.above
                and found.adjusted is None
            )
        counts.append(dict(count))
    return index, counts


def describe(estimate: Estimate) -> dict[str, float]:
    """Return an odds ratio per 10 dB with its 95% interval."""
    spread = estimate.limit * estimate.error
    low, middle, high = np.exp(
        [estimate.value - spread, estimate.value, estimate.value + spread]
    )
    return {
        "odds_ratio": middle,
        "low": low,
        "high": high,
        "t": estimate.t,
        "t_needed": estimate.limit,
    }


def share_with_interval(
    group: ear_weight.Group, flag: Flags, among: Flags
) -> dict[str, float]:
    """Return a weighted share in a subgroup with its 95% interval."""
    mean, covariance = survey_mean(
        group.design, flag.astype(float)[:, None], among
    )
    share = float(mean[0])
    spread = float(limit_of(group.design) * covariance[0, 0] ** 0.5)
    return {"share": share, "low": share - spread, "high": share + spread}


def classifier(
    group: ear_weight.Group,
    flagged: Flags,
    frustrated: Flags,
    known: Flags,
) -> dict[str, Any]:
    """Return how well a score above zero marks frustrated adults.

    The four counts are people. The rates use the survey weights.
    """
    return {
        "counts": {
            "flagged and frustrated": int(
                (known & flagged & frustrated).sum()
            ),
            "flagged, never that frustrated": int(
                (known & flagged & ~frustrated).sum()
            ),
            "missed": int((known & ~flagged & frustrated).sum()),
            "unflagged, never that frustrated": int(
                (known & ~flagged & ~frustrated).sum()
            ),
        },
        **{
            name: share_with_interval(group, flag, known & among)
            for name, flag, among in (
                ("flagged", flagged, known),
                ("sensitivity", flagged, frustrated),
                ("specificity", ~flagged, ~frustrated),
                ("positive predictive value", frustrated, flagged),
                ("negative predictive value", ~frustrated, ~flagged),
            )
        },
    }


def pilot_result(group: ear_weight.Group, level: Floats) -> dict[str, Any]:
    """Return the pilot estimates for adults with a score of zero."""
    table = group.table
    known = table["included"].to_numpy(bool) & np.isfinite(level)
    zero = scores_zero(table).to_numpy(bool) & known
    weight = table["weight"].to_numpy(float)
    ever, often = level > 0, level > 1

    def share(flag: Flags, among: Flags) -> float:
        return float(np.average(flag[among], weights=weight[among]))

    result: dict[str, Any] = {
        "people_scoring_zero": int(zero.sum()),
        "estimates": {
            "main": describe(hearing_effect(group, level)),
            "adjusted": describe(hearing_effect(group, level, adjusted=True)),
            "main without device users": describe(
                hearing_effect(group, level, drop=("device_or_unknown",))
            ),
            "fully adjusted": describe(
                hearing_effect(group, level, extra=CONFOUNDERS)
            ),
            "fully adjusted, with depression": describe(
                hearing_effect(
                    group, level, extra=(*CONFOUNDERS, "depression")
                )
            ),
        },
        "lost_to_the_fully_adjusted_version": int(
            (
                zero
                & ~table[["tinnitus", "high_worse", *CONFOUNDERS]]
                .notna()
                .all(axis=1)
                .to_numpy(bool)
            ).sum()
        ),
        "depression_score_unknown": int(
            (zero & table["depression"].isna().to_numpy(bool)).sum()
        ),
        "share_scoring_zero": {
            "all adults": share(zero, known),
            "ever frustrated": share(zero, known & ever),
            "usually or always frustrated": share(zero, known & (level > 2)),
        },
        "ever_frustrated_by_worse_ear_level": {},
    }
    for low, high in BANDS:
        among = (
            zero
            & table["worse"].gt(low).to_numpy(bool)
            & table["worse"].le(high).to_numpy(bool)
        )
        result["ever_frustrated_by_worse_ear_level"][
            f"{low} to {high} dB"
        ] = {
            "people": int(among.sum()),
            "ever": share(ever, among),
            "half the time or more": share(often, among),
        }
        for name, flag in (("ever", ever), ("half the time or more", often)):
            result["ever_frustrated_by_worse_ear_level"][
                f"{low} to {high} dB"
            ][f"{name}, with interval"] = share_with_interval(
                group, flag, among
            )
    gains = {
        start: impairment(table["worse"].to_numpy(float), start)
        for start in (25.0, 15.0)
    }
    result["score_as_classifier"] = {
        f"start at {start:.0f} dB, {name}": classifier(
            group, worse > 0, flag, known
        )
        for start, worse in gains.items()
        for name, flag in (("ever", ever), ("half the time or more", often))
    }
    moved = zero & (gains[15.0] > 0)
    result["moved_above_zero_by_a_15_dB_start"] = {
        "people": int(moved.sum()),
        "never frustrated": int((moved & ~ever).sum()),
        "ever": share_with_interval(group, ever, moved),
        "ever, among those still at zero": share_with_interval(
            group, ever, zero & ~moved
        ),
    }
    terms = starting_level.main_terms(table, group.survey, adjusted=False)
    result["odds_ratio_by_cutoff"] = [
        describe(
            ear_weight.worse_ear_estimate(
                fit_ordinal(
                    terms,
                    np.where(known, level > cutoff, np.nan).astype(float),
                    group.design,
                    zero,
                ),
                group.design,
            )
        )
        for cutoff in range(4)
    ]
    return result


def main(runs: int) -> tuple[dict[str, Any], dict[str, int]]:
    """Run the pilot and the simulations."""
    pilot, level, groups = prepare()
    totals: list[list[dict[str, float]]] = [
        [defaultdict(float) for _ in groups] for _ in WORLDS
    ]
    tasks = [
        (i, part) for part in range(runs // BLOCK) for i in range(len(WORLDS))
    ]
    with ProcessPoolExecutor(WORKERS) as pool:
        for index, counts in pool.map(block, tasks):
            for total, count in zip(totals[index], counts, strict=True):
                for name, value in count.items():
                    total[name] += value
    simulated = []
    failed = 0
    for index, (world, by_survey) in enumerate(
        zip(WORLDS, totals, strict=True)
    ):
        for survey, total in zip(
            surveys.CONFIRMATION, by_survey, strict=True
        ):
            ended = sum(
                total.get(c.value, 0) for c in starting_level.Conclusion
            )
            if ended != runs:
                msg = f"A {survey.name} run ended without a conclusion."
                raise RuntimeError(msg)
            # Geometric means over the fitted runs; none if none fitted.
            typical: dict[str, float | None] = {}
            for name in ("main", "adjusted"):
                summed = total.pop(f"{name} total")
                fitted = total.pop(f"{name} fitted")
                typical[name] = (
                    float(np.exp(summed / fitted)) if fitted else None
                )
            whole = {
                name: int(value) for name, value in sorted(total.items())
            }
            failed += whole.get(starting_level.Conclusion.FAILED.value, 0)
            entry = {
                "survey": survey.name,
                **asdict(world),
                **asdict(SETTINGS[index][1]),
                "typical_odds_ratio": typical,
            }
            simulated.append({**entry, "counts": whole})
    result = {
        "pilot": pilot_result(pilot, level),
        "people_scoring_zero": {
            g.survey.name: int(scores_zero(g.table).sum()) for g in groups
        },
        "runs": runs,
        "first_seed": FIRST_SEED,
        "simulated": simulated,
    }
    adjusted_failures = sum(
        entry["counts"]["adjusted failed to fit"] for entry in simulated
    )
    requested = runs * len(WORLDS) * len(groups)
    return result, {
        "requested": requested,
        "finished": requested - failed,
        "failed": failed,
        "adjusted_versions_that_failed_to_fit": adjusted_failures,
    }


if __name__ == "__main__":
    save_runs("starting_level", FIRST_SEED, BLOCK, main)
