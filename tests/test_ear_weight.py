"""The ear-weight tests must find the truth in invented surveys."""

from dataclasses import replace
from itertools import product

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from ear_rule import ear_weight as e
from ear_rule.hearing import ama_score, impairment
from ear_rule.surveys import OLDER, YOUNGER, Survey


def group(seed: int, survey: Survey = YOUNGER, people: int = 6000) -> e.Group:
    """An invented survey whose ears differ more than in NHANES."""
    rng = np.random.default_rng(seed)
    ears = rng.gamma(2.0, 15.0, (people, 2)).clip(0, 110)
    stratum = rng.integers(0, 15, people)
    table = pd.DataFrame(
        {
            "weight": rng.uniform(0.5, 2.0, people),
            "stratum": stratum,
            "unit": rng.integers(0, 2, people),
            "age": rng.uniform(
                survey.ages[0], survey.ages[0] + 50, people
            ).clip(0, 80),
            "male": rng.integers(0, 2, people).astype(float),
            "better": ears.min(axis=1),
            "worse": ears.max(axis=1),
            "included": rng.random(people) > 0.05,
            "high_better": ears.min(axis=1) * 1.2,
            "high_worse": ears.max(axis=1) * 1.2 + rng.uniform(0, 20, people),
            "device_or_unknown": rng.random(people) < 0.03,
            "tinnitus": (rng.random(people) < 0.15).astype(float),
        }
    )
    return e.Group.prepare(table, survey)


def answers(
    g: e.Group, share: float, seed: int, curved: bool = False
) -> e.Floats:
    rng = np.random.default_rng(seed)
    better, worse = (impairment(g.table[c]) for c in ("better", "worse"))
    score = (1 - share) * better + share * worse
    effect = np.sqrt(score) * 0.5 if curved else score * 0.06
    latent = effect + rng.logistic(size=len(score))
    return np.digitize(latent, [1.5, 2.5, 3.5, 4.5]).astype(float)


def test_score_at_the_rule_share_is_the_ama_score() -> None:
    better, worse = np.array([20.0, 40.0]), np.array([65.0, 60.0])
    curve = e.score_curve(better, worse, e.RULE_SHARE)
    np.testing.assert_allclose(
        curve[0] * 10, ama_score(impairment(better), impairment(worse))
    )


def test_ear_curve_keeps_the_ratio_in_every_band() -> None:
    zero = np.zeros(1)
    for level in (15.0, 25.0, 40.0, 90.0):
        from_better = sum(e.ear_curve(np.array([level]), zero, e.RULE_SHARE))
        from_worse = sum(e.ear_curve(zero, np.array([level]), e.RULE_SHARE))
        assert from_better / from_worse == pytest.approx(5.0)


def test_people_recorded_as_80_get_their_own_term() -> None:
    g = group(1, OLDER, people=200)
    table = g.table.assign(age=np.where(g.table["age"] > 45, 80.0, 72.0))
    older, younger = (
        e.model_terms(table, survey) for survey in (OLDER, YOUNGER)
    )
    np.testing.assert_array_equal(older[:, 2], table["age"] == 80)
    # The younger survey has age squared in its place.
    assert older.shape == younger.shape


def test_unknown_tinnitus_is_left_out_of_that_check_only() -> None:
    g = group(6)
    level = answers(g, 0.5, 7)
    unknown = e.Group.prepare(
        g.table.assign(tinnitus=g.table["tinnitus"].where(g.table.index > 9)),
        YOUNGER,
    )
    assert unknown.estimate(level) == g.estimate(level)
    assert unknown.estimate(level, extra=("tinnitus",)) != g.estimate(
        level, extra=("tinnitus",)
    )


@pytest.mark.parametrize("curved", [False, True])
def test_a_true_rule_is_rarely_rejected(curved: bool) -> None:
    g = group(1)
    hits = [g.estimate(answers(g, 1 / 6, s, curved)).above for s in range(60)]
    # A one-sided 2.5% test passes 4 times or fewer in 60 runs 98% of
    # the time.
    assert sum(hits) <= 4


@pytest.mark.parametrize("test", ["score", "shape"])
def test_a_large_share_is_found_and_the_allowed_shares_hold_it(
    test: e.Test,
) -> None:
    g = group(2)
    level = answers(g, 0.5, 3)
    assert g.estimate(level, test=test).above
    kept = e.shares_kept(
        [g], [level], np.array([0.05, 1 / 6, 0.5, 0.95]), test
    )
    assert 0.5 in kept
    assert 0.1667 not in kept


def test_pooling_weights_by_precision() -> None:
    pooled = e.pool([e.Estimate(1.0, 1.0, 15), e.Estimate(4.0, 0.5, 25)])
    assert pooled.value == pytest.approx((1 * 1 + 4 * 4) / 5)
    assert pooled.error == pytest.approx(5**-0.5)
    # Welch-Satterthwaite.
    assert pooled.freedom == pytest.approx(25 / (1 / 15 + 16 / 25))


def test_difference_between_equal_surveys_is_nil() -> None:
    one = e.Estimate(1.0, 0.5, 15)
    assert e.difference_p(one, one) == pytest.approx(1.0)
    a, b = np.random.default_rng(1).normal(0, [1, 3], (12, 2)).T
    means = [
        e.Estimate(x.mean(), x.std(ddof=1) / 12**0.5, 11) for x in (a, b)
    ]
    assert e.difference_p(*means) == pytest.approx(
        stats.ttest_ind(a, b, equal_var=False).pvalue
    )
    assert e.difference_p(one, e.Estimate(5.0, 0.5, 25)) < 0.001


def test_evaluate_finds_a_large_share_in_two_surveys() -> None:
    groups = [group(4), group(5, OLDER)]
    found = e.evaluate(
        groups, [answers(g, 0.6, 6 + i) for i, g in enumerate(groups)]
    )
    assert e.conclude(found) in (
        e.Conclusion.WORSE_EAR_COUNTS_MORE,
        e.Conclusion.SURVEYS_DIFFER,
    )
    assert found.everyone.above


UP, FLAT, DOWN = (e.Estimate(v, 1.0, 40) for v in (4.0, 0.0, -4.0))
BASE = e.Findings(UP, UP, UP, FLAT, 0.5, FLAT)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"surveys_differ_p": 0.01}, e.Conclusion.SURVEYS_DIFFER),
        ({}, e.Conclusion.WORSE_EAR_COUNTS_MORE),
        ({"with_tinnitus": FLAT}, e.Conclusion.MORE_UNCONFIRMED),
        ({"without_devices": FLAT}, e.Conclusion.MORE_UNCONFIRMED),
        (
            {"everyone": DOWN, "with_tinnitus": DOWN},
            e.Conclusion.WORSE_EAR_COUNTS_LESS,
        ),
        (
            {"everyone": DOWN, "with_tinnitus": FLAT},
            e.Conclusion.INCONCLUSIVE,
        ),
        (
            {"everyone": FLAT, "against_large_share": DOWN},
            e.Conclusion.LARGE_SHARE_RULED_OUT,
        ),
        (  # the adjusted test also rejects one sixth, so 5:1 is not supported
            {
                "everyone": FLAT,
                "with_tinnitus": DOWN,
                "against_large_share": DOWN,
            },
            e.Conclusion.INCONCLUSIVE,
        ),
        ({"everyone": FLAT}, e.Conclusion.INCONCLUSIVE),
        ({"everyone": FLAT, "score": DOWN}, e.Conclusion.INCONCLUSIVE),
    ],
)
def test_each_row_of_the_decision_table(
    changes: dict[str, e.Estimate], expected: e.Conclusion
) -> None:
    assert e.conclude(replace(BASE, **changes)) is expected


def test_every_combination_reaches_a_conclusion() -> None:
    reached = {
        e.conclude(e.Findings(*values, p, FLAT))
        for values in product((UP, FLAT, DOWN), repeat=4)
        for p in (0.01, 0.5)
    }
    assert reached == set(e.Conclusion)
