"""The ranked probability score, written by hand."""

import numpy as np
from numpy.typing import NDArray


def ranked_probability_score(
    probabilities: NDArray[np.float64], answers: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Return one score per person, where 0 is best and 1 is worst.

    ``probabilities`` has a row per person and a column per answer, from
    never (0) to always (4). ``answers`` holds the answer each person
    gave. Raise a ``ValueError`` if an answer is missing or outside 0 to
    4, or if a row of probabilities does not add up to 1.
    """
    raise NotImplementedError
