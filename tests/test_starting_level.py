"""The main test must find early frustration only where it exists."""

from dataclasses import replace

import numpy as np
import pytest

from ear_rule import starting_level as s
from ear_rule.ear_weight import Estimate, Floats, Group
from ear_rule.surveys import OLDER, YOUNGER
from test_ear_weight import group


def answers(
    g: Group, start: float, seed: int, high_tones: float = 0.0
) -> Floats:
    """Frustration that rises with hearing loss above a level."""
    rng = np.random.default_rng(seed)
    both = (g.table["better"] + g.table["worse"]).to_numpy(float) / 2
    latent = np.maximum(both - start, 0) * 0.12 + rng.logistic(size=len(both))
    latent += high_tones * g.table["high_worse"].to_numpy(float)
    return np.digitize(latent, [1.0, 2.0, 3.0, 4.0]).astype(float)


def test_only_adults_with_two_ears_at_25_db_or_better_score_zero() -> None:
    g = group(1)
    table = g.table.assign(
        better=[25.0, 10.0, 25.0] * 2000, worse=[25.0, 25.5, 25.0] * 2000
    )
    table["included"] = [True, True, False] * 2000
    assert s.scores_zero(table).tolist()[:3] == [True, False, False]


@pytest.mark.parametrize("survey", [YOUNGER, OLDER])
def test_a_low_start_is_found(survey: s.Survey) -> None:
    g = group(2, survey)
    found = s.evaluate(g, answers(g, 0.0, 3))
    assert found.main is not None
    # 0.12 per dB, per 10 dB.
    assert found.main.value == pytest.approx(1.2, abs=0.35)
    assert found.conclusion is s.Conclusion.BEGINS_BELOW


def test_a_start_at_25_db_is_rarely_reported_as_lower() -> None:
    g = group(4)
    found = [
        s.hearing_effect(g, answers(g, 25.0, seed)) for seed in range(80)
    ]
    assert np.mean([f.above for f in found]) < 0.1
    assert np.mean([abs(f.t) < f.limit for f in found]) == pytest.approx(
        0.95, abs=0.06
    )


def test_people_above_25_db_do_not_affect_the_result() -> None:
    g = group(5)
    level = answers(g, 0.0, 6)
    other = np.where(s.scores_zero(g.table), level, 4 - level)
    assert s.hearing_effect(g, level) == s.hearing_effect(g, other)


def test_high_tones_are_held_constant_in_the_adjusted_test() -> None:
    g = group(7)
    # Only 4 to 8 kHz matters here.
    level = answers(g, 200.0, 8, high_tones=0.08)
    found = s.evaluate(g, level)
    assert found.conclusion is s.Conclusion.CAUSE_OPEN


def test_a_failed_fit_is_reported_as_failed() -> None:
    g = group(9, people=400)
    assert s.evaluate(g, np.zeros(400)).conclusion is s.Conclusion.FAILED


UP, FLAT, DOWN = (Estimate(v, 0.5, 40) for v in (4.0, 0.0, -4.0))


@pytest.mark.parametrize(
    ("main", "adjusted", "expected"),
    [
        (None, UP, s.Conclusion.FAILED),
        (UP, UP, s.Conclusion.BEGINS_BELOW),
        (UP, FLAT, s.Conclusion.CAUSE_OPEN),
        (UP, None, s.Conclusion.CAUSE_OPEN),
        (DOWN, DOWN, s.Conclusion.OPPOSITE),
        (replace(FLAT, error=0.05), FLAT, s.Conclusion.LITTLE_EFFECT),
        (FLAT, UP, s.Conclusion.INCONCLUSIVE),
    ],
)
def test_each_row_of_the_decision_table(
    main: Estimate | None, adjusted: Estimate | None, expected: s.Conclusion
) -> None:
    assert s.conclude(main, adjusted) is expected


def test_a_value_exactly_at_the_limit_does_not_pass() -> None:
    limit = UP.limit
    assert (
        s.conclude(Estimate(limit, 1.0, 40), UP) is s.Conclusion.INCONCLUSIVE
    )
