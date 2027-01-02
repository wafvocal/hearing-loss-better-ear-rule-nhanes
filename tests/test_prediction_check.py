"""The prediction check's error measure, average and kept share."""

import numpy as np
import pytest

from check_prediction_design import compatible
from ear_rule.ordinal import Design
from ear_rule.prediction import (
    folds_of,
    losses,
    refit_cutoffs,
    share_kept,
    survey_mean,
)


def test_error_measure_matches_worked_examples() -> None:
    """Sure and right scores 0, and sure and opposite 1.

    A 50% chance at every cutoff scores 0.25.
    """
    terms, beta = np.zeros((2, 1)), np.zeros(1)
    answers = np.array([0.0, 4.0])
    sure_of_never = np.full(4, 50.0)
    assert losses(terms, beta, sure_of_never, answers) == pytest.approx(
        [0.0, 1.0]
    )
    assert losses(terms, beta, np.zeros(4), answers) == pytest.approx(
        [0.25, 0.25]
    )


def test_a_missing_answer_stops_the_scoring() -> None:
    with pytest.raises(ValueError, match="needs an answer"):
        losses(np.zeros((1, 1)), np.zeros(1), np.zeros(4), np.array([np.nan]))


def design(units: list[int]) -> Design:
    return Design(
        np.array([1.0, 3.0, 2.0, 2.0]),
        np.array([0, 0, 1, 1]),
        np.array(units),
    )


def test_survey_average_matches_a_hand_calculation() -> None:
    """Weights 1, 3, 2, 2 and values 4, 0, 2, 6 average 20/8."""
    mean, covariance = survey_mean(
        design([0, 1, 2, 3]), np.array([[4.0], [0.0], [2.0], [6.0]])
    )
    totals = np.array([1 * 1.5, 3 * -2.5, 2 * -0.5, 2 * 3.5]) / 8
    by_hand = (totals[0] - totals[1]) ** 2 + (totals[2] - totals[3]) ** 2
    assert mean[0] == pytest.approx(2.5)
    assert covariance[0, 0] == pytest.approx(by_hand)


def test_a_stratum_with_one_unit_stops_the_average() -> None:
    with pytest.raises(ValueError, match="single sampling unit"):
        survey_mean(design([0, 1, 2, 2]), np.ones((4, 1)))


def test_people_left_out_keep_their_sampling_unit_in_the_variance() -> None:
    values = np.array([[4.0], [0.0], [2.0], [np.nan]])
    include = np.array([True, True, True, False])
    mean, covariance = survey_mean(design([0, 1, 2, 3]), values, include)
    assert mean[0] == pytest.approx(8 / 6)
    assert covariance[0, 0] > 0


def test_kept_share_needs_a_clear_improvement_by_the_challenger() -> None:
    clear = share_kept(np.array([9.0, 10.0]), np.diag([0.01, 0.01]), 2.0)
    assert clear is not None
    share, low, high = clear
    assert share == pytest.approx(0.9)
    assert low < share < high
    assert (
        share_kept(np.array([9.0, 10.0]), np.diag([0.01, 30.0]), 2.0) is None
    )
    assert (
        share_kept(np.array([1.0, -10.0]), np.diag([0.01, 0.01]), 2.0) is None
    )


def test_refitted_cutoffs_recover_the_true_ones() -> None:
    rng = np.random.default_rng(3)
    link = rng.normal(size=4000)
    true = np.array([0.8, 1.8, 2.6, 3.5])
    noise = rng.logistic(size=4000)
    level = (link[:, None] + noise[:, None] > true).sum(axis=1).astype(float)
    found = refit_cutoffs(link, level, np.ones(4000), np.arange(4.0))
    np.testing.assert_allclose(found, true, atol=0.15)
    assert (np.diff(found) > 0).all()


def test_refitting_removes_a_shift_in_overall_frustration() -> None:
    """A model trained before frustration rose loses its extra error."""
    rng = np.random.default_rng(4)
    link = rng.normal(size=4000)
    true = np.array([0.8, 1.8, 2.6, 3.5])
    noise = rng.logistic(size=4000)
    level = (link[:, None] + noise[:, None] > true).sum(axis=1).astype(float)
    terms, beta = link[:, None], np.ones(1)
    stale = losses(terms, beta, true + 0.5, level).mean()
    cutoffs = refit_cutoffs(link, level, np.ones(4000), true + 0.5)
    assert losses(terms, beta, cutoffs, level).mean() < stale


def test_each_stratum_spreads_its_units_over_the_folds() -> None:
    strata = np.repeat(np.arange(15), 2)
    d = Design(np.ones(30), strata, np.arange(30))
    fold = folds_of(d, np.random.default_rng(0))
    for stratum in range(15):
        assert len(set(fold[strata == stratum])) == 2
    assert set(np.bincount(fold)) == {6}


def test_the_distance_finds_a_pilot_far_from_the_invented_ones() -> None:
    rng = np.random.default_rng(5)
    found = rng.normal(size=(400, 4)).tolist()
    assert compatible(found, np.zeros(4))["compatible"]
    assert not compatible(found, np.full(4, 3.0))["compatible"]
