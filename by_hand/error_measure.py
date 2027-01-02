"""A second version of the ranked probability score.

The package works with the chance of answering above each cutoff. This
version starts from the five answer probabilities and works with the
chance of answering at or below each one.
"""

import numpy as np
from numpy.typing import NDArray

ANSWERS = np.arange(5)  # never, seldom, half the time, usually, always
# Sums of decimals can miss 1 by a tiny rounding error.
TOLERANCE = 1e-6


def ranked_probability_score(
    probabilities: NDArray[np.float64], answers: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Return one score per person, where 0 is best and 1 is worst.

    ``probabilities`` has a row per person and a column per answer, from
    never (0) to always (4). ``answers`` holds the answer each person
    gave. Raise a ``ValueError`` if the tables differ in length, if an
    answer is missing or outside 0 to 4, or if a row holds a missing or
    negative probability or does not add up to 1.
    """
    if probabilities.shape != (len(answers), len(ANSWERS)):
        msg = "Every answer needs one row of five probabilities."
        raise ValueError(msg)
    if not np.isin(answers, ANSWERS).all():
        msg = "Every answer must be 0, 1, 2, 3 or 4."
        raise ValueError(msg)
    # A missing probability fails both comparisons.
    valid = (probabilities >= -TOLERANCE).all(axis=1) & (
        np.abs(probabilities.sum(axis=1) - 1) <= TOLERANCE
    )
    if not valid.all():
        msg = (
            "These rows are not valid probabilities: "
            f"{np.flatnonzero(~valid).tolist()}."
        )
        raise ValueError(msg)
    # Everyone answers at or below "always", so four cutoffs remain.
    cutoffs = ANSWERS[:-1]
    predicted = probabilities.cumsum(axis=1)[:, cutoffs]
    happened = answers[:, None] <= cutoffs
    score: NDArray[np.float64] = ((predicted - happened) ** 2).mean(axis=1)
    return score
