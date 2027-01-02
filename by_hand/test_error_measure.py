"""Worked examples for the error measure."""

import numpy as np
import pytest
from error_measure import ranked_probability_score

EVEN = [0.2, 0.2, 0.2, 0.2, 0.2]


def score(probabilities: list[float], answer: float) -> float:
    found = ranked_probability_score(
        np.array([probabilities]), np.array([answer])
    )
    assert found.shape == (1,)
    return float(found[0])


def test_even_chances_and_the_middle_answer() -> None:
    assert score(EVEN, 2) == pytest.approx(0.1)


def test_the_example_in_the_instructions() -> None:
    assert score([0.5, 0.2, 0.1, 0.1, 0.1], 1) == pytest.approx(0.0975)


def test_a_sure_prediction_is_perfect_or_as_wrong_as_possible() -> None:
    assert score([1, 0, 0, 0, 0], 0) == pytest.approx(0)
    assert score([1, 0, 0, 0, 0], 4) == pytest.approx(1)


def test_a_near_miss_costs_less_than_a_far_one() -> None:
    near = score([0, 1, 0, 0, 0], 0)
    far = score([0, 0, 0, 0, 1], 0)
    assert near < far


def test_each_person_gets_their_own_score() -> None:
    found = ranked_probability_score(
        np.array([EVEN, [1, 0, 0, 0, 0], [0.5, 0.2, 0.1, 0.1, 0.1]]),
        np.array([2, 4, 1]),
    )
    assert found == pytest.approx([0.1, 1.0, 0.0975])


@pytest.mark.parametrize("answer", [np.nan, -1, 5])
def test_a_missing_or_impossible_answer_is_refused(answer: float) -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        score(EVEN, answer)


def test_a_missing_probability_is_refused() -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        score([0.5, 0.2, 0.1, 0.1, np.nan], 1)


def test_a_negative_probability_is_refused() -> None:
    with pytest.raises(ValueError, match="not valid"):
        score([1.2, -0.2, 0.0, 0.0, 0.0], 1)


def test_an_answer_without_probabilities_is_refused() -> None:
    with pytest.raises(ValueError, match="one row"):
        ranked_probability_score(np.array([EVEN]), np.array([1, 2]))


@pytest.mark.parametrize(
    ("answer", "expected"),
    [(0, 0.3), (1, 0.15), (2, 0.1), (3, 0.15), (4, 0.3)],
)
def test_even_chances_cost_most_at_the_ends(
    answer: int, expected: float
) -> None:
    assert score(EVEN, answer) == pytest.approx(expected)


def test_probabilities_must_add_up_to_one() -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        score([0.5, 0.2, 0.1, 0.1, 0.0], 1)
