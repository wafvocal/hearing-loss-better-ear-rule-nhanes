"""Shared invented survey for the model tests."""

from typing import NamedTuple

import numpy as np
import pytest

from ear_rule.ordinal import Design, Floats


class Invented(NamedTuple):
    x: Floats
    level: Floats
    design: Design
    beta: Floats


def invent(seed: int, people: int = 3000, strata: int = 12, unit_effect: float = 0.0) -> Invented:
    rng = np.random.default_rng(seed)
    stratum = rng.integers(0, strata, people)
    unit = 2 * stratum + rng.integers(0, 2, people)
    x = np.column_stack([rng.normal(size=people), rng.exponential(size=people)])
    beta = np.array([0.5, -0.3])
    shift = rng.normal(0, unit_effect, 2 * strata)[unit] if unit_effect else 0.0
    latent = x @ beta + shift + rng.logistic(size=people)
    level = np.digitize(latent, [0.0, 1.0, 2.0, 3.0]).astype(float)
    weight = rng.uniform(0.5, 3.0, people)
    return Invented(x, level, Design(weight / weight.mean(), stratum, unit), beta)


@pytest.fixture(scope="session")
def invented() -> Invented:
    return invent(1, unit_effect=0.2)
