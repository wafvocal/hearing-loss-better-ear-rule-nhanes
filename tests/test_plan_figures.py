"""Figures quoted in the plan must equal the stored results.

Tables are built again from the results files, row by row, and every row
must stand in the plan. Each builder names the plan's label for a stored
setting.
"""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLAN = (ROOT / "docs" / "ANALYSIS_PLAN.md").read_text(encoding="utf-8")
CHALLENGER = "average and gap, 6 terms"


def stored(name: str) -> dict[str, Any]:
    path = ROOT / "results" / f"{name}.json"
    content: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return content


def percent(share: float) -> str:
    """Return a whole percentage, with halves rounded up."""
    return f"{int(100 * share + 0.5 + 1e-9)}%"


def interval(found: Mapping[str, float]) -> str:
    low, high = percent(found["low"]), percent(found["high"])
    return f"{percent(found['share'])} ({low} to {high})"


def ratio(found: Mapping[str, float], low: str, high: str) -> str:
    return f"({found[low]:.2f} to {found[high]:.2f})"


def units(value: float) -> str:
    """Return a gain in the plan's units of 1 in 100,000."""
    return str(round(1e5 * value))


def pilot_rows() -> list[str]:
    found = stored("starting_level")["pilot"]
    names = {
        "main": "Main test, adjusted for age and sex",
        "main without device users": "Also without hearing-device users",
        "adjusted": "Also adjusted for tinnitus and hearing at 4 to 8 kHz",
    }
    rows = []
    for name, label in names.items():
        e = found["estimates"][name]
        value = f"{e['odds_ratio']:.2f} {ratio(e, 'low', 'high')}"
        rows.append(f"| {label} | {value} |")
    bands = {
        "-20 to 10 dB": "10 dB or less",
        "10 to 15 dB": "Above 10, up to 15 dB",
        "15 to 20 dB": "Above 15, up to 20 dB",
        "20 to 25 dB": "Above 20, up to 25 dB",
    }
    for band, label in bands.items():
        b = found["ever_frustrated_by_worse_ear_level"][band]
        ever = interval(b["ever, with interval"])
        often = interval(b["half the time or more, with interval"])
        rows.append(f"| {label} | {b['people']:,} | {ever} | {often} |")
    at_25, at_15 = (
        found["score_as_classifier"][f"start at {start} dB, ever"]
        for start in (25, 15)
    )
    rows += [
        f"({rate}) | {interval(at_25[rate])} | {interval(at_15[rate])} |"
        for rate in (
            "sensitivity",
            "specificity",
            "positive predictive value",
            "negative predictive value",
        )
    ]
    return rows


def sample_rows() -> list[str]:
    counts = stored("sample_counts")
    rows = []
    for name, people in counts["steps"].items():
        numbers = [
            f"{people[step]:,}"
            for step in (
                "in_age_range",
                "tested",
                "both_ears_complete",
                "own_answers",
            )
        ]
        ages = "70 and over" if name == "2017-20" else "20 to 69"
        rows.append(f"| {ages} | {' | '.join(numbers)} |")
    younger, older = (counts["surveys"][s] for s in ("2015-16", "2017-20"))
    crossing, lost = (
        "possible_cross_hearing",
        "score_zero_lost_to_the_adjusted_version",
    )
    rows += [
        f"({younger[crossing]} in 2015-16 and {older[crossing]} in 2017-",
        f"{younger[lost]} in 2015-16 and {older[lost]} in 2017-2020",
        f"{younger['score_zero']:,} in the 2015-16 survey and "
        f"{older['score_zero']} in the 2017-2020",
    ]
    called = sum(s["retests_called_for"] for s in counts["surveys"].values())
    absent = sum(s["retests_absent"] for s in counts["surveys"].values())
    rows.append(f"{absent} of the {called} required retests")
    return rows


def main_test_rows() -> list[str]:
    runs = 1000
    found = stored("starting_level")["simulated"]
    columns = (
        "frustration rises below 25 dB, also after adjustment",
        "frustration rises below 25 dB, before adjustment only",
        "little or no effect below 25 dB",
        "inconclusive",
    )
    rows = []
    for younger, older in zip(found[::2], found[1::2], strict=True):
        cells = [f"{younger['typical_odds_ratio']['adjusted']:.2f}"]
        cells += [
            percent(younger["counts"].get(c, 0) / runs) for c in columns
        ]
        cells.append(percent(older["counts"].get(columns[0], 0) / runs))
        rows.append(f" | {' | '.join(cells)} |")
    return rows


PREDICTION = {
    "hearing has no effect": "Tinnitus only, with no effect of hearing",
    "25 dB, 5:1": "Score as written: 25 dB, 5:1",
    "25 dB, 5:1, and high tones": "Score as written, and high tones",
    "25 dB, 5:1, and high tones, more frustration": (
        "The same, with more frustration overall in 2015-16"
    ),
    "25 dB, equal ears": "Start at 25 dB, equal ears",
    "15 dB, 5:1": "Start at 15 dB, 5:1",
    "15 dB, equal ears": "Start at 15 dB, equal ears",
    "gradual from 10 dB, 5:1": (
        "Gradual rise from 10 dB, 5:1, with high tones"
    ),
    "gradual from 10 dB, equal ears": (
        "Gradual rise from 10 dB, equal ears, with high tones"
    ),
    "as in the pilot": "Setting that matches the pilot",
    "as in the pilot, half the effect": (
        "The same with every hearing effect halved"
    ),
    "as in the pilot, more frustration": (
        "Setting that matches the pilot, with more frustration overall in "
        "2015-16"
    ),
    "as in the pilot, less frustration": (
        "Setting that matches the pilot, with less frustration overall in "
        "2015-16"
    ),
}


def prediction_rows() -> list[str]:
    rows = []
    for name, found in stored("prediction_design")["simulated"][
        "2015-16"
    ].items():
        refitted, trained = found["recalibrated"], found["as_trained"]
        cells = [
            refitted["gain_above_zero"][CHALLENGER],
            trained["gain_above_zero"][CHALLENGER],
            refitted["claim"],
            refitted["claim_if_the_main_test_alone_passes"],
            refitted["gain_below_zero"][CHALLENGER],
        ]
        shares = " | ".join(percent(c) for c in cells)
        rows.append(f"| {PREDICTION[name]} | {shares} |")
    return rows


def pilot_trial_rows() -> list[str]:
    trial = stored("prediction_design")["pilot"]
    labels = {
        "no predictors": "No information about the person",
        "sex and age only": "Sex and age, without hearing",
        "25 dB, equal ears": "25 dB start, equal ears",
        "25 dB, free ear weight": "25 dB start, any weight for the worse ear",
        "15 dB, 5:1": "15 dB start, 5:1",
        CHALLENGER: (
            "Average of both ears and their gap, six terms (the challenger)"
        ),
        "average and gap, 4 terms": "The same with four terms",
        "15 dB, equal ears": "15 dB start, equal ears",
        "each ear, 10 terms": "Each ear separately, ten terms",
    }
    average = trial["average"]
    rows = []
    for name, label in labels.items():
        low, high = (units(v) for v in trial["range"][name])
        cells = [
            units(average["all"][name]),
            f"{low} to {high}",
            units(average["zero scores"][name]),
            units(average["other scores"][name]),
        ]
        rows.append(f"| {label} | {' | '.join(cells)} |")
    return rows


def compatible_rows() -> list[str]:
    """Return the compatible settings, and check that no other is."""
    rows = []
    for name, found in stored("prediction_design")["invented_pilots"].items():
        if not found["real_pilot"]["compatible"]:
            continue
        cells = [
            f"{found[key]['typical']:.2f} {ratio(found[key], 'from', 'to')}"
            for key in ("odds_ratio_main", "odds_ratio_adjusted")
        ]
        for key in ("gain_of_the_score", "challenger_gain"):
            low, high = units(found[key]["from"]), units(found[key]["to"])
            cells.append(f"{units(found[key]['typical'])} ({low} to {high})")
        cells.append(f"{found['real_pilot']['distance']:.1f}")
        rows.append(f"| {PREDICTION[name]} | {' | '.join(cells)} |")
    assert len(rows) == 5
    return rows


def formula_rows() -> list[str]:
    found = stored("formula_recovery")["settings"]
    formulas = list(found)[:4]
    rows = []
    for setting in found.values():
        picked = setting["picked_on_later_survey"]
        folded = setting["picked_by_cross_validation"]
        cells = [percent(picked[f]) for f in formulas]
        cells.append(percent(sum(folded[f] for f in formulas[2:])))
        cells.append(str(int(1e5 * setting["regret"]["mean"] + 0.5)))
        rows.append(f" | {' | '.join(cells)} |")
    return rows


def chance_rows() -> list[str]:
    """Return the quoted chances that the pilot's best pick is right."""
    found = stored("formula_recovery")["chance_a_pick_is_right"][
        "picked_on_later_survey"
    ]
    rows = []
    for sense, text in (
        ("one of the four is true", "would be right about"),
        ("right ear weight", "would have the right ear weight"),
    ):
        c = found[sense]["15 dB, equal ears"]
        low, high = percent(c["low"]), percent(c["high"])
        rows.append(
            f"{text} {percent(c['chance'])} of the time ({low} to {high})"
        )
    return rows


def calibration_rows() -> list[str]:
    inside = [
        g["low"] <= g["predicted"] <= g["high"]
        for cutoffs in stored("pilot_calibration").values()
        for groups in cutoffs
        for g in groups
    ]
    return [f"In {sum(inside)} of these {len(inside)} groups"]


def unequal_rows() -> list[str]:
    formulas = stored("formula_grid")["AMA slope"]["formulas"]
    found = {
        f["start"]: f["ears_with_unequal_scores"] for f in formulas.values()
    }
    people = stored("sample_counts")["pilot_answers"]["answered"]
    share = {start: percent(n / people) for start, n in found.items()}
    return [
        f"only {found[25]} of the {people:,} pilot adults ({share[25]},",
        f"grows to {found[15]:,} ({share[15]})",
        f"at 10 dB to {found[10]:,} ({share[10]})",
    ]


def grid_rows() -> list[str]:
    grid = stored("formula_grid")
    found = list(grid["AMA slope"]["formulas"].values())
    rows = []
    for first in range(0, 30, 6):
        line = found[first : first + 6]
        moved = [f["moved_by_5_points_or_more"] for f in line]
        cells = [
            f"{line[0]['start']:g} dB",
            *(units(f["average_gain"]) for f in line),
            percent(line[0]["score_zero"]),
            f"{percent(min(moved))} to {percent(max(moved))}",
        ]
        rows.append(f"| {' | '.join(cells)} |")
    honest = grid["AMA slope"]["picked_without_the_people_it_is_judged_on"]
    first_one = honest["first_grouping"]
    rows.append(
        f"{units(honest['average_gain'])} units on average and "
        f"{units(first_one['gain'])} ({units(first_one['low'])} to "
        f"{units(first_one['high'])}) in the first grouping"
    )
    hindsight = grid["AMA slope"]["hindsight_gain_of_the_winner"]
    rows.append(f"gains {units(hindsight)} units in hindsight")
    return rows


def balance_rows() -> list[str]:
    found = stored("leakage_and_balance")
    folds = found["leakage"]["folds_formed_from"]
    whole, single = (
        units(folds[kind]["challenger_gain"])
        for kind in ("whole sampling units", "people")
    )
    assert found["leakage"]["people_in_two_surveys"] == 0
    shuffled = found["leakage"][
        "gain_over_no_predictors_with_shuffled_answers"
    ]
    assert all(s["mean"] < 0 for s in shuffled.values())
    rows = [
        f"{whole} units with whole sampling units kept together and "
        f"{single} with people"
    ]
    cutoffs = found["rare_answers"]["challenger_gain_by_cutoff"]
    for c in cutoffs.values():
        low, high = units(c["low"]), units(c["high"])
        share = percent(c["share_of_the_score_error"])
        rows.append(f" | {share} | {units(c['gain'])} ({low} to {high}) |")
    for name in ("main", "adjusted"):
        e = found["groups"]["odds_ratios_corrected_for_people_left_out"][name]
        rows.append(f"{e['odds_ratio']:.2f} {ratio(e, 'low', 'high')}")
    gaps = found["groups"]["gap_from_the_pilot"]["2015-16"].values()
    assert 0.10 < max(abs(g) for g in gaps) < 0.11
    for name in ("main", "adjusted"):
        e = found["groups"]["odds_ratios_corrected_with_depression_as_well"][
            name
        ]
        rows.append(f"{e['odds_ratio']:.2f} {ratio(e, 'low', 'high')}")
    return rows


@pytest.mark.parametrize(
    "build",
    [
        balance_rows,
        chance_rows,
        grid_rows,
        calibration_rows,
        unequal_rows,
        pilot_rows,
        sample_rows,
        main_test_rows,
        prediction_rows,
        pilot_trial_rows,
        compatible_rows,
        formula_rows,
    ],
)
def test_the_plan_quotes_the_stored_results(build: Any) -> None:
    rows = build()
    assert rows
    assert [row for row in rows if row not in PLAN] == []
