"""Counts the people left at each step of the study."""

from collections.abc import Mapping, Sequence
from pathlib import Path

from ear_rule.starting_level import scores_zero
from ear_rule.surveys import (
    FRUSTRATION,
    Survey,
    frustration_level,
    load_survey,
    read_files,
)

# Each step keeps part of the group above it. The second text says who
# leaves.
STEPS: Mapping[str, tuple[str, str]] = {
    "in_survey_file": ("In the survey file", ""),
    "examined": (
        "Examined at a mobile center",
        "People who were interviewed only",
    ),
    "in_age_range": (
        "In the study's age range",
        "Ages outside 20 to 69, or under 70 in 2017-2020",
    ),
    "tested": ("With a hearing record", "People with a blank hearing record"),
    "both_ears_complete": (
        "Both ears complete at 0.5, 1, 2 and 3 kHz",
        "People with at least one of the eight levels missing",
    ),
    "own_answers": (
        "Answered the interview themselves",
        "People whose answers came from someone else",
    ),
    "score_zero": ("AMA score of zero", "People with a score above zero"),
}
# Each analysis starts from a step above and adds what it needs.
ANALYSES: Mapping[str, tuple[str, str]] = {
    "question_1": (
        "Question 1, main test",
        "AMA score of zero and a frustration answer",
    ),
    "question_1_adjusted": (
        "Question 1, adjusted version",
        "The same, with tinnitus and 4 to 8 kHz hearing known",
    ),
    "question_2": (
        "Question 2",
        "Both ears complete and a frustration answer",
    ),
}
CLOSED = "closed"


def count_steps(
    survey: Survey, data: Path, docs: Path, with_answers: bool
) -> dict[str, int | None]:
    """Return the people left at each step and in each analysis.

    Analyses depend on who answered the frustration question, so they
    stay ``None`` unless the answers are requested, which the plan lock
    allows for the pilot only until the plan is final.
    """
    files = read_files(survey, data, docs)
    table = load_survey(
        survey, data, docs, (FRUSTRATION,) if with_answers else ()
    )
    zero = scores_zero(table)
    counts: dict[str, int | None] = {
        "in_survey_file": len(files.demographics),
        "examined": len(table),
        "in_age_range": int(table["age"].between(*survey.ages).sum()),
        "tested": int((table["eligible"] & table["tested"]).sum()),
        "both_ears_complete": int(table["complete"].sum()),
        "own_answers": int(table["included"].sum()),
        "score_zero": int(zero.sum()),
        **dict.fromkeys(ANALYSES),
    }
    if with_answers:
        answered = frustration_level(table[FRUSTRATION]).notna()
        known = (
            table[["tinnitus", "high_better", "high_worse"]]
            .notna()
            .all(axis=1)
        )
        counts["question_1"] = int((zero & answered).sum())
        counts["question_1_adjusted"] = int((zero & answered & known).sum())
        counts["question_2"] = int((table["included"] & answered).sum())
    return counts


def _row(cells: Sequence[str]) -> str:
    return f"| {' | '.join(cells)} |"


def steps_table(counts: Mapping[str, Mapping[str, int | None]]) -> str:
    """Return two Markdown tables, with a column for each survey.

    The first shows the steps and the second shows the analyses.
    """
    surveys = list(counts)
    rule = _row(["---"] * (2 + len(surveys)))
    lines = [_row(["Step", "Who leaves at this step", *surveys]), rule]
    before: dict[str, int] = {}
    for key, (label, leaving) in STEPS.items():
        cells = []
        for survey in surveys:
            people = counts[survey][key]
            if people is None:
                msg = f"{key} has no count for {survey}."
                raise ValueError(msg)
            share = (
                f" ({100 * people / before[survey]:.0f}%)"
                if survey in before
                else ""
            )
            cells.append(f"{people:,}{share}")
            before[survey] = people
        lines.append(_row([label, leaving, *cells]))
    lines += ["", _row(["Analysis", "Who it needs", *surveys]), rule]
    for key, (label, needs) in ANALYSES.items():
        people_by_survey = (counts[survey][key] for survey in surveys)
        cells = [CLOSED if n is None else f"{n:,}" for n in people_by_survey]
        lines.append(_row([label, needs, *cells]))
    return "\n".join(lines)
