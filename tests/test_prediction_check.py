"""The prediction check's error measure, average and kept share."""

import numpy as np
import pytest

from check_prediction_design import losses, share_kept, survey_mean
from ear_rule.ordinal import Design


def test_error_measure_matches_worked_examples() -> None:
    """Sure and right scores 0, sure and opposite 1, even odds 0.25."""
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
