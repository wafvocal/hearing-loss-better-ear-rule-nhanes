# Second versions of two functions

This folder holds a second version of two small functions where a silent mistake would change the results. Each one follows the written rules below and uses a different method from the package. The tests require both versions to agree.

| Function | File | What it protects |
|---|---|---|
| Error measure | [error_measure.py](error_measure.py) | Every result of the second question, which asks how well a model predicts frustration |
| Join check | [join_check.py](join_check.py) | Every table, because each survey arrives as three files that must be matched person by person |

The second versions were written after the package, with its code already known. Their agreement guards against slips in the code and later edits. A rule that is wrong on this page would be wrong in both versions.

## The error measure

A model gives each person five probabilities, one for each answer from never (0) to always (4). The ranked probability score says how far those probabilities were from the answer the person gave. A low score is good, and predicting "seldom" for someone who said "never" costs less than predicting "always".

The scale has four cutoffs: above 0, above 1, above 2 and above 3. Two numbers are compared at each one:

1. The predicted probability that the person's answer is above the cutoff
2. What happened: 1 if the answer was above the cutoff, and 0 if it was at or below it

The score is the average of the four squared differences. Here is one person worked out on paper, with predicted probabilities of 0.5, 0.2, 0.1, 0.1 and 0.1 and the answer "seldom" (1).

| Cutoff | Predicted chance of being above | What happened | Squared difference |
|---|---|---|---|
| Above 0 | 0.5 | 1 | 0.25 |
| Above 1 | 0.3 | 0 | 0.09 |
| Above 2 | 0.2 | 0 | 0.04 |
| Above 3 | 0.1 | 0 | 0.01 |

The four values add up to 0.39, so the score is 0.39 / 4 = 0.0975.

The package computes the chance of being above each cutoff straight from the model. The second version adds up the five probabilities to get the chance of being at or below it. Both give the same squared difference, because each pair of chances adds up to 1.

The function refuses input that cannot be scored: a missing answer, an answer outside 0 to 4, a missing or negative probability, or probabilities that do not add up to 1. It allows a difference of 0.000001, since computers store decimals with tiny rounding errors.

## The join check

NHANES gives every person a number called `SEQN`, and the study matches its files on that number. Two mistakes can slip through an ordinary join without an error message. A person who appears twice in one file is counted twice, and a person in the hearing file who is absent from the demographics file disappears.

The function receives two tables: `people`, which lists everyone in the survey, and `other`, which covers some of them. It follows five rules:

1. Stop if a number appears twice in either table
2. Stop if `other` holds a number that `people` lacks
3. Stop if both tables have a column of the same name, apart from `SEQN`
4. Otherwise return `people` with the columns of `other` added, in the same order and with the same number of rows
5. Leave the added columns empty for people whom `other` leaves out

The package uses a pandas merge with its checks turned on, while the second version checks the numbers itself and then looks each person up. An error message names the respondent or the column that caused it.

## Running the comparison

These tests run with the rest of the suite on every push. The error measure is compared on 2,000 invented predictions. The join is compared on the real files of all three surveys when they are on the computer, and it is skipped elsewhere.

```powershell
uv run pytest by_hand --no-cov
```

## Why the functions work this way

The score looks at cutoffs because counting correct guesses would reward a useless model. In the pilot, 73% of people said "never", so a model that always predicts "never" would be right 73% of the time without using any information about hearing.

Equal chances of 0.2 for every answer give a score that depends on what the person said. It is 0.30 for "never" or "always", 0.15 for "seldom" or "usually", and 0.10 for "about half the time".

A person who appears twice in both files would become four rows after an ordinary join, so one person would be counted four times. People without a hearing record stay in the table because the survey design needs every examined person for a correct variance, and because the count at each step starts from them.
