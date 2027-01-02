"""Bad data must stop a run and name the file and the problem."""

import numpy as np
import pandas as pd
import pytest

from ear_rule import checks
from ear_rule.checks import DataCheckError


def table(**columns: list[float]) -> pd.DataFrame:
    rows = len(next(iter(columns.values())))
    return pd.DataFrame({"SEQN": np.arange(1.0, rows + 1), **columns})


def test_a_repeated_person_is_refused() -> None:
    with pytest.raises(
        DataCheckError, match="DEMO repeats 1 people, such as 7"
    ):
        checks.one_row_per_person(
            pd.DataFrame({"SEQN": [5.0, 7.0, 7.0]}), "DEMO"
        )


def test_a_row_without_a_person_is_refused() -> None:
    with pytest.raises(
        DataCheckError, match="1 rows without a respondent number"
    ):
        checks.one_row_per_person(
            pd.DataFrame({"SEQN": [5.0, np.nan]}), "DEMO"
        )


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("AUQ110", 6.0),
        ("AUQ191", 3.0),
        ("RIAGENDR", 0.0),
        ("RIDAGEYR", 81.0),
        ("RIDAGEYR", 40.5),
        ("AUXU500R", 12.0),
        ("AUXR5CL", 125.0),
        ("AUXU8KL", 999.0),
        ("WTMEC2YR", -1.0),
        ("WTMECPRP", np.inf),
    ],
)
def test_a_value_outside_the_list_is_refused(
    column: str, value: float
) -> None:
    with pytest.raises(
        DataCheckError, match=f"{column} in FILE holds 1 unexpected"
    ):
        checks.allowed_values(
            table(
                **{column: [5.0 if column.startswith("AUX") else 1.0, value]}
            ),
            "FILE",
        )


def test_known_codes_and_gaps_in_answers_pass() -> None:
    checks.allowed_values(
        table(
            RIDAGEYR=[0.0, 80.0, 45.0],
            WTMEC2YR=[0.0, 1.5, 9e5],
            AUQ110=[1.0, 9.0, np.nan],
            AUXU500R=[-10.0, 666.0, 888.0],
            AUXR3KL=[120.0, np.nan, np.nan],
        ),
        "FILE",
    )


@pytest.mark.parametrize("column", checks.COMPLETE)
def test_design_columns_may_have_no_gaps(column: str) -> None:
    with pytest.raises(
        DataCheckError, match=f"{column} in DEMO is missing for 1"
    ):
        checks.allowed_values(table(**{column: [1.0, np.nan]}), "DEMO")


def test_a_column_without_a_list_is_refused() -> None:
    with pytest.raises(DataCheckError, match="AUQ999 in FILE has no list"):
        checks.allowed_values(table(AUQ999=[1.0]), "FILE")


def test_people_missing_from_the_demographics_file_are_refused() -> None:
    people = pd.DataFrame({"SEQN": [1.0, 2.0]})
    other = pd.DataFrame({"SEQN": [2.0, 3.0], "AUQ110": [5.0, 5.0]})
    with pytest.raises(DataCheckError, match="AUQ has 1 people outside"):
        checks.add_columns(people, other, "AUQ")


def test_adding_columns_keeps_everyone_once() -> None:
    people = pd.DataFrame({"SEQN": [3.0, 1.0, 2.0]})
    joined = checks.add_columns(
        people, pd.DataFrame({"SEQN": [2.0], "x": [9.0]}), "AUQ"
    )
    assert joined["SEQN"].tolist() == [3.0, 1.0, 2.0]
    assert joined["x"].tolist()[2] == 9.0
    assert joined["x"].isna().sum() == 2


def test_a_respondent_number_with_a_fraction_is_refused() -> None:
    with pytest.raises(DataCheckError, match=r"not whole, such as 7\.5"):
        checks.one_row_per_person(pd.DataFrame({"SEQN": [5.0, 7.5]}), "DEMO")


def test_a_stratum_of_no_survey_is_refused() -> None:
    with pytest.raises(DataCheckError, match="SDMVSTRA in DEMO"):
        checks.allowed_values(table(SDMVSTRA=[90.0, 104.0]), "DEMO")


def test_an_otoscopy_column_needs_its_own_list() -> None:
    with pytest.raises(DataCheckError, match=r"AUXROTSP in AUX has no list"):
        checks.allowed_values(table(AUXROTSP=[1.0, 2.0]), "AUX")
