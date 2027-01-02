"""Small tables with known answers for the join check."""

import pandas as pd
import pytest
from join_check import join_people


@pytest.fixture
def people() -> pd.DataFrame:
    return pd.DataFrame({"SEQN": [3, 1, 2], "age": [30, 41, 52]})


def test_columns_are_added_to_the_right_person(people: pd.DataFrame) -> None:
    other = pd.DataFrame({"SEQN": [1, 2, 3], "level": [10, 20, 30]})
    found = join_people(people, other)
    assert found["SEQN"].tolist() == [3, 1, 2]
    assert found["age"].tolist() == [30, 41, 52]
    assert found["level"].tolist() == [30, 10, 20]


def test_people_without_a_match_stay_with_an_empty_cell(
    people: pd.DataFrame,
) -> None:
    other = pd.DataFrame({"SEQN": [1], "level": [10]})
    found = join_people(people, other)
    assert len(found) == 3
    assert found["level"].isna().tolist() == [True, False, True]


def test_a_repeated_person_in_the_second_table_is_refused(
    people: pd.DataFrame,
) -> None:
    people["SEQN"] = [3, 1, 41]
    other = pd.DataFrame({"SEQN": [1, 41, 41], "level": [10, 20, 25]})
    with pytest.raises(ValueError, match="41"):
        join_people(people, other)


def test_a_repeated_person_in_the_first_table_is_refused() -> None:
    people = pd.DataFrame({"SEQN": [58, 58], "age": [30, 31]})
    other = pd.DataFrame({"SEQN": [58], "level": [10]})
    with pytest.raises(ValueError, match="58"):
        join_people(people, other)


def test_someone_unknown_is_refused(people: pd.DataFrame) -> None:
    other = pd.DataFrame({"SEQN": [1, 99], "level": [10, 20]})
    with pytest.raises(ValueError, match="99"):
        join_people(people, other)


def test_a_column_in_both_tables_is_refused(people: pd.DataFrame) -> None:
    other = pd.DataFrame({"SEQN": [1], "age": [10]})
    with pytest.raises(ValueError, match="age"):
        join_people(people, other)


def test_rows_keep_their_labels(people: pd.DataFrame) -> None:
    people.index = pd.Index([7, 8, 9])
    other = pd.DataFrame({"SEQN": [2], "level": [20]})
    found = join_people(people, other)
    assert found.index.tolist() == [7, 8, 9]
    assert found.loc[9, "level"] == 20


def test_the_original_tables_stay_as_they_were(people: pd.DataFrame) -> None:
    other = pd.DataFrame({"SEQN": [1], "level": [10]})
    before = people.copy(), other.copy()
    join_people(people, other)
    pd.testing.assert_frame_equal(people, before[0])
    pd.testing.assert_frame_equal(other, before[1])
