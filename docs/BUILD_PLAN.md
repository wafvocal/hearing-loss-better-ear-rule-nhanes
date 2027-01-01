# Build plan

This page lists the work that turns the [analysis plan](ANALYSIS_PLAN.md) into results, and the extensions that follow once the core study is released. Each stage ends with a check that either passes or fails.

## Core study

| Stage | Work | Finished when |
|---|---|---|
| 1. Data checks | One row per person in every file, counted matches, a flag for readings at the loudest tone, and a table from tested to analyzed people | A file with a repeated person stops the run, and the counts from 4,500 tested to 3,835 analyzed pilot adults add up |
| 2. Prediction | Formulas, fixed groups for cross-validation, stored models, ranked probability score, gains with their errors, the split by score, and calibration | Worked examples match by hand, both parts of a gain add up to the total, and each person is predicted once per model by a model that never saw their sampling unit |
| 3. Telling formulas apart | Simulations of picking the right formula and of regret, and the pilot comparison of 30 formulas | Requested, finished and failed runs add up for every setting |
| 4. Remaining checks | Exclusion weights, answers given by someone else, leaving out one person, and the comparison of starting levels | Each check in the plan has code and a test |
| 5. Repeatable runs | One command for the pilot, a record of each run with its code version, data checksums, seeds and counts, and a small invented survey for automated tests | A clean copy rebuilds the pilot results, and a failed run leaves the previous results in place |
| 6. Report on the pilot | Every table and figure, with invented answers in place of the confirmation surveys | Every number in the text traces to a results file |
| 7. Confirmation | Tag the plan, open the answers and run the three questions once | The code matches the tagged version |
| 8. Release | Final report, model description and limits | A clean copy reproduces the report |

Stages 1 to 6 use the pilot and invented answers only, so they can start as soon as the plan is approved.

## Figures in the report

Four figures carry the findings, and each answers one question.

| Figure | Question it answers |
|---|---|
| Frustration by hearing level, with the 25 dB start marked | Does frustration rise where the score is still zero? |
| Gain over the score, split into people with a score of zero and everyone else | Who gains from a more detailed model? |
| Prediction error across 30 formulas, beside the change in people's scores | Do formulas that predict alike also score people alike? |
| How often the right formula is picked, beside the regret | When does good prediction reveal the right formula? |

A diagram of the data steps and a table of who was included accompany them.

## If time runs short

The order below protects the main question, and the first item is dropped first.

1. The pilot comparison of 30 formulas, which shrinks to the four main ones
2. Results by age group and by difference between the ears
3. Exclusion weights
4. The ear-weight test on the confirmation surveys, which moves to the first extension

The data checks, question 1 with its adjusted version, the single scoring of 2015-16 and the formula simulations all stay.

## Extensions after the core release

Each extension is separate, starts from the released results and is labeled exploratory. They are listed in the suggested order.

| Extension | What it adds | Skills shown | Finished when |
|---|---|---|---|
| A. Local data tables and SQL checks | Respondent, hearing and feature tables in Parquet, with DuckDB queries that audit them | Data engineering | An interrupted run resumes without repeated rows, and every count matches the core study |
| B. Richer measurements and a second model | Each tone in each ear, tones above 3 kHz, and a small boosted-tree model tuned inside the training groups | Machine learning | Every model uses the same people and groups, and the result is reported even if nothing improves |
| C. Wider simulations | All 30 formulas as the truth, more settings, and the survey size needed to tell formulas apart | Statistics | Every rate has an interval and a count of failed runs |
| D. Model package | Scoring a batch of people, a version for the model and its inputs, and a return to an earlier version | Machine learning engineering | Missing or reordered inputs are refused |
| E. Claim checker | Code that compares written claims with the results file, then a language model on the same test sentences | AI evaluation | Both are scored on sentences kept out of development, including the errors they approve |
| F. A second scoring rule | The same method on another published score | Research | The code runs on it with new settings alone |

Three of the ideas considered are left out because the data or the purpose of the study rules them out. Deep learning lacks the data, with 61 "always" answers in the pilot. A model for severe loss in one ear lacks the people, with 23 across two surveys. A public prediction service would invite use on real patients, which lies beyond what this study can justify.
