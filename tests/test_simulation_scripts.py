"""The simulation scripts must count every run, failed ones included."""

import json
from pathlib import Path
from typing import Any

import pytest

import check_prediction_design
import run_simulations
import run_starting_level
from ear_rule import prediction, surveys
from ear_rule.starting_level import Conclusion


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty project folder that the scripts write to."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "data_files.json").write_text('{"files": {}}')
    monkeypatch.setattr(run_simulations, "ROOT", tmp_path)
    return tmp_path


def save(
    monkeypatch: pytest.MonkeyPatch, runs_asked: str, finished: int
) -> None:
    monkeypatch.setattr("sys.argv", ["script", runs_asked])

    def simulate(asked: int) -> tuple[dict[str, Any], dict[str, int]]:
        counts = {"requested": asked, "finished": finished, "failed": 0}
        return {"runs": asked}, counts

    run_simulations.save_runs("demo", 7, 10, simulate)


@pytest.mark.parametrize("asked", ["5", "15"])
def test_an_uneven_number_of_runs_is_refused(
    root: Path, monkeypatch: pytest.MonkeyPatch, asked: str
) -> None:
    with pytest.raises(ValueError, match="multiple of 10"):
        save(monkeypatch, asked, int(asked))


def test_a_short_run_is_a_trial(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save(monkeypatch, "20", 20)
    assert (root / "trial" / "demo.json").exists()
    assert not (root / "results").exists()


def test_a_full_run_is_stored_with_its_settings(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save(monkeypatch, "1000", 1000)
    path = root / "results" / "runs" / "demo.json"
    assert json.loads(path.read_text())["settings"] == {
        "runs": 1000,
        "first_seed": 7,
    }


def test_runs_that_vanish_stop_the_script(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(RuntimeError):
        save(monkeypatch, "20", 19)
    assert not (root / "trial").exists()


class OneProcess:
    """Stands in for the pool and runs every block here."""

    def __init__(self, size: int) -> None:
        self.map = map

    def __enter__(self) -> "OneProcess":
        return self

    def __exit__(self, *error: object) -> None:
        return None


def test_failed_fits_are_counted_for_both_versions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One main fit and two adjusted fits fail in every 50 runs."""

    def block(task: tuple[int, int]) -> tuple[int, list[dict[str, float]]]:
        count = {
            Conclusion.FAILED.value: 1.0,
            Conclusion.INCONCLUSIVE.value: 49.0,
            "main failed to fit": 1.0,
            "adjusted failed to fit": 2.0,
            "main fitted": 49.0,
            "adjusted fitted": 48.0,
            "main total": 0.0,
            "adjusted total": 0.0,
        }
        return task[0], [dict(count), dict(count)]

    class Group:
        def __init__(self, survey: surveys.Survey) -> None:
            self.survey, self.table = survey, None

    groups = [Group(survey) for survey in surveys.CONFIRMATION]
    monkeypatch.setattr(
        run_starting_level, "prepare", lambda: (None, None, groups)
    )
    monkeypatch.setattr(run_starting_level, "block", block)
    monkeypatch.setattr(run_starting_level, "ProcessPoolExecutor", OneProcess)
    monkeypatch.setattr(run_starting_level, "pilot_result", lambda *_: {})
    monkeypatch.setattr(
        run_starting_level, "scores_zero", lambda _: surveys.pd.Series([True])
    )
    result, counts = run_starting_level.main(100)
    places = 2 * len(run_starting_level.WORLDS)
    assert counts == {
        "requested": 100 * places,
        "finished": 98 * places,
        "failed": 2 * places,
        "adjusted_versions_that_failed_to_fit": 4 * places,
    }
    assert result["simulated"][0]["counts"]["adjusted failed to fit"] == 4


@pytest.mark.parametrize(
    ("main", "adjusted", "claim", "earlier_rule"),
    [
        (True, True, 1.0, 1.0),
        (True, False, 0.0, 1.0),
        (False, True, 0.0, 0.0),
    ],
)
def test_a_claim_needs_both_parts_of_question_one(
    main: bool, adjusted: bool, claim: float, earlier_rule: float
) -> None:
    gain = {prediction.CHALLENGER: 3.0, "zero scores": 1.0}
    run = {
        "recalibrated": {"gain": gain, "t": gain, "kept": None},
        "limit": 2.1,
        "main": main,
        "adjusted": adjusted,
    }
    found = check_prediction_design.rates([run, run], "recalibrated")
    assert found["claim"] == claim
    assert found["claim_if_the_main_test_alone_passes"] == earlier_rule
