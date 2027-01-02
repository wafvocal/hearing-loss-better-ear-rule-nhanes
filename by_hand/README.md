# Two pieces written by hand

The author of this project writes two small functions here before reading the package versions, and then compares the two. Agreement gives a second check on two places where a silent mistake would change the results. The instructions below are addressed to the author.

| Piece | File to complete | What it protects |
|---|---|---|
| 1. Error measure | [error_measure.py](error_measure.py) | Every result of the second question, which asks how well a model predicts frustration |
| 2. Join check | [join_check.py](join_check.py) | Every table, because each survey arrives as three files that must be matched person by person |

Each piece should take about an hour and a half. Until both are finished, leave these files closed: `scripts/check_prediction_design.py`, `scripts/check_formula_recovery.py`, `src/ear_rule/checks.py`, `src/ear_rule/surveys.py`, and their tests.

## Piece 1: the error measure

A model gives each person five probabilities, one for each answer from never (0) to always (4). The ranked probability score says how far those probabilities were from the answer the person gave. A low score is good, and predicting "seldom" for someone who said "never" costs less than predicting "always".

The scale has four cutoffs: above 0, above 1, above 2 and above 3. At each one, compare two numbers:

1. The predicted probability that the person's answer is above the cutoff
2. What happened: 1 if the answer was above the cutoff, and 0 if it was at or below it

The score is the average of the four squared differences. Here is one person worked out by hand, with predicted probabilities of 0.5, 0.2, 0.1, 0.1 and 0.1 and the answer "seldom" (1).

| Cutoff | Predicted chance of being above | What happened | Squared difference |
|---|---|---|---|
| Above 0 | 0.5 | 1 | 0.25 |
| Above 1 | 0.3 | 0 | 0.09 |
| Above 2 | 0.2 | 0 | 0.04 |
| Above 3 | 0.1 | 0 | 0.01 |

The four values add up to 0.39, so the score is 0.39 / 4 = 0.0975.

Work out a second person on paper before writing any code: probabilities of 0.2 for every answer, and the answer "about half the time" (2). The first test holds the result. Then write the function for one person, and extend it to a whole table of people.

The function must also refuse input that cannot be scored. Raise a `ValueError` if an answer is missing or falls outside 0 to 4, if a probability is missing, or if a person's probabilities do not add up to 1. Computers store decimals with tiny rounding errors, so 0.5 + 0.2 + 0.1 + 0.1 + 0.1 can come out as 0.9999999999999999. Allow a small difference, such as 0.000001.

## Piece 2: the join check

NHANES gives every person a number called `SEQN`, and the study matches its files on that number. Two mistakes can slip through a join without any error message. A person who appears twice in one file is counted twice, and a person in the hearing file who is absent from the demographics file disappears.

The function receives two tables: `people`, which lists everyone in the survey, and `other`, which covers some of them. It must follow four rules:

1. Raise a `ValueError` if a number appears twice in either table
2. Raise a `ValueError` if `other` holds a number that `people` lacks
3. Otherwise return `people` with the columns of `other` added, in the same order and with the same number of rows
4. Leave the added columns empty for people whom `other` leaves out

Start by writing down, on paper, what each rule should do with a table of three people. The error messages should name the number that caused the problem, because that is the first thing you will want to know.

## Running the tests

Each function starts out unfinished, so its tests fail at first. Run them as often as you like while you work.

```powershell
uv run pytest by_hand/test_error_measure.py --no-cov -n 0
```

```powershell
uv run pytest by_hand/test_join_check.py --no-cov -n 0
```

When all of them pass, compare both functions with the package. This uses 2,000 invented predictions and, if the survey files are on the computer, the real 2011-12 files.

```powershell
uv run pytest by_hand/compare_with_package.py --no-cov -n 0
```

A disagreement is worth as much as a match. Work out which version follows the rules above, and write down what the other one did differently.

## Questions to answer afterwards

Each question below tests whether the reasoning is clear, so answer it aloud with the page closed.

1. Why does the score look at cutoffs, when it could count how often the top prediction was right? About 73% of the pilot said "never", so what would a model score on that count if it always predicted "never"?
2. What score does a model get if it gives every answer a chance of 0.2, whatever the person said?
3. What would happen to the sample size if one person appeared twice in both files?
4. Why does the function return people who are missing from the hearing file, when they have no hearing levels?
