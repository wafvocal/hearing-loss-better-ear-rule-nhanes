"""The survey model must match other software and known truths."""

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from statsmodels.genmod.families import Binomial
from statsmodels.genmod.generalized_linear_model import GLM
from statsmodels.miscmodels.ordinal_model import OrderedModel

from conftest import Invented, invent
from ear_rule.ordinal import (
    Design,
    FitError,
    fit_ordinal,
    jackknife_covariance,
)


def equal_weights(data: Invented) -> Design:
    return Design(
        np.ones(len(data.level)), data.design.stratum, data.design.unit
    )


def test_matches_statsmodels_with_equal_weights(invented: Invented) -> None:
    ours = fit_ordinal(invented.x, invented.level, equal_weights(invented))
    theirs = OrderedModel(
        invented.level.astype(int), invented.x, distr="logit"
    ).fit(method="bfgs", disp=False, gtol=1e-8)
    np.testing.assert_allclose(ours.beta, theirs.params[:2], atol=1e-5)
    assert ours.deviance == pytest.approx(-2 * theirs.llf, abs=1e-5)
    assert ours.thresholds[0] == pytest.approx(theirs.params[2], abs=1e-5)


def test_whole_number_weights_equal_repeated_people(
    invented: Invented,
) -> None:
    times = np.random.default_rng(0).integers(1, 4, len(invented.level))
    design = invented.design
    weighted = Design(times.astype(float), design.stratum, design.unit)
    rows = np.repeat(np.arange(len(times)), times)
    repeated = Design(
        np.ones(len(rows)), design.stratum[rows], design.unit[rows]
    )
    one = fit_ordinal(invented.x, invented.level, weighted)
    two = fit_ordinal(invented.x[rows], invented.level[rows], repeated)
    np.testing.assert_allclose(one.beta, two.beta, atol=1e-6)
    np.testing.assert_allclose(one.covariance, two.covariance, rtol=1e-5)


def test_two_levels_equal_weighted_logistic_regression(
    invented: Invented,
) -> None:
    yes = (invented.level > 1).astype(float)
    ours = fit_ordinal(invented.x, yes, invented.design)
    terms = np.column_stack([np.ones(len(yes)), invented.x])
    theirs = GLM(
        yes, terms, family=Binomial(), freq_weights=invented.design.weight
    ).fit()
    np.testing.assert_allclose(ours.beta, theirs.params[1:], atol=1e-6)


def test_jackknife_agrees_with_linearization(invented: Invented) -> None:
    linear = fit_ordinal(
        invented.x, invented.level, invented.design
    ).covariance
    jackknife = jackknife_covariance(
        invented.x, invented.level, invented.design
    )
    ratio = np.sqrt(np.diag(jackknife) / np.diag(linear))
    np.testing.assert_allclose(ratio, 1.0, atol=0.05)


def test_rescaling_weights_changes_nothing(invented: Invented) -> None:
    design = invented.design
    larger = Design(design.weight * 1000, design.stratum, design.unit)
    one = fit_ordinal(invented.x, invented.level, design)
    two = fit_ordinal(invented.x, invented.level, larger)
    np.testing.assert_allclose(one.beta, two.beta, atol=1e-6)
    np.testing.assert_allclose(one.covariance, two.covariance, rtol=1e-4)


def test_intervals_cover_the_truth_with_correlated_units() -> None:
    inside = []
    for seed in range(150):
        data = invent(seed + 10, people=800, unit_effect=0.3)
        fit = fit_ordinal(data.x, data.level, data.design)
        error = np.abs(fit.beta - data.beta) / np.sqrt(
            np.diag(fit.covariance)
        )
        # 95% limit of t with 12 degrees of freedom.
        inside.append(error < 2.179)
    assert np.mean(inside) == pytest.approx(0.95, abs=0.045)


def test_people_outside_the_group_still_count_in_the_design() -> None:
    data = invent(3)
    # The group has nobody in the first sampling unit.
    group = data.design.unit != 0
    kept = fit_ordinal(data.x, data.level, data.design, group)
    table = pd.DataFrame(
        {
            "weight": data.design.weight,
            "stratum": data.design.stratum,
            "unit": data.design.unit,
        }
    )
    dropped = Design.from_table(table[group])
    assert (
        data.design.degrees_of_freedom(),
        dropped.degrees_of_freedom(),
    ) == (12, 11)
    assert np.isfinite(kept.covariance).all()
    with pytest.raises(FitError, match="one sampling unit"):
        fit_ordinal(data.x[group], data.level[group], dropped)


def test_gaps_in_unit_numbers_are_refused() -> None:
    data = invent(3)
    design = Design(
        data.design.weight, data.design.stratum, data.design.unit + 1
    )
    with pytest.raises(FitError, match="without gaps"):
        fit_ordinal(data.x, data.level, design)


def test_unusable_input_is_refused(invented: Invented) -> None:
    x = invented.x.copy()
    x[0, 0] = np.nan
    with pytest.raises(FitError, match="lacks a value"):
        fit_ordinal(x, invented.level, invented.design)
    with pytest.raises(FitError, match="same value"):
        fit_ordinal(np.ones_like(x), invented.level, invented.design)


def test_perfect_separation_is_refused_or_reported() -> None:
    data = invent(5, people=300)
    level = (data.x[:, 0] > 0).astype(float)
    with pytest.raises((FitError, np.linalg.LinAlgError)):
        fit_ordinal(data.x[:, :1], level, data.design)


@pytest.mark.skipif(
    shutil.which("Rscript") is None, reason="R is installed in CI only"
)
def test_matches_the_r_survey_package(
    invented: Invented, tmp_path: Path
) -> None:
    design = invented.design
    group = invented.x[:, 1] < 2
    pd.DataFrame(
        {
            "y": invented.level,
            "a": invented.x[:, 0],
            "b": invented.x[:, 1],
            "w": design.weight,
            "s": design.stratum,
            "u": design.unit,
            "g": group,
        }
    ).to_csv(tmp_path / "data.csv", index=False)
    script = Path(__file__).parent / "survey_check.R"
    subprocess.run(["Rscript", str(script), str(tmp_path)], check=True)
    theirs = pd.read_csv(tmp_path / "result.csv")
    ours = fit_ordinal(invented.x, invented.level, design, group)
    np.testing.assert_allclose(ours.beta, theirs["estimate"], atol=2e-4)
    np.testing.assert_allclose(
        np.sqrt(np.diag(ours.covariance)), theirs["se"], rtol=5e-3
    )
