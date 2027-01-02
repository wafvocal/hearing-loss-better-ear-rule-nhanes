# Build plan

This page lists the work that turns the [analysis plan](ANALYSIS_PLAN.md) into results, and the extensions that follow once the core study is released. Each stage ends with a check that either passes or fails.

## Core study

| Stage | Work | Finished when |
|---|---|---|
| 1. Data checks and run records | One row per person in every file, counted matches, allowed values for every column, checksums at the start of each run, and a table from tested to analyzed people. A record of each run with its code version, seeds and counts, and a small invented version of the three surveys for automated tests | A file with a repeated person stops the run, a failed run leaves earlier results in place, and the counts for all three surveys equal the stored ones |
| 2. Count audit in SQL | The same counts, and totals of every value the models use, written a second time as DuckDB queries on the survey files | Both versions agree on every figure, and a planted error in any counting rule or model value is caught |
| 3. Prediction | Formulas, fixed groups for cross-validation, ranked probability score, gains with their errors, the split by score, calibration, and the trained models in one file | Worked examples match by hand, the survey averages match the R `survey` package, the two parts of a gain add up, and reloaded models give the same predictions |
| 4. Telling formulas apart | Simulations of picking the right formula and of regret, and the pilot comparison of 30 formulas | A noiseless truth returns its own formula, results match the earlier script within simulation error, every rate has an interval, and requested, finished and failed runs add up |
| 5. Remaining checks and the lock | Exclusion weights, the test of equal slopes across the cutoffs, the third version on each survey, Korn-Graubard intervals, leaving out one person, starting levels and the range of ear weights. The full lock described below | Each check in the plan has code and a test. A test shows that the lock refuses a change to the plan, models, code, packages or data, refuses a second run, and opens the frustration answers before the other questions |
| 6. Report on the pilot | Every table and figure, with invented answers in place of the confirmation surveys and marked as invented on each page | Every number in the text traces to a results file |
| 7. Code review and rehearsal | An independent review of the code, then every simulation again with package code, then a full run from a clean copy on invented answers, with the lock in use | All findings are closed, the plan quotes the new simulation figures, and the rehearsal ends with one conclusion per question |
| 8. Lock and confirmation | Tag the plan, record the lock file, open the frustration answers and run the questions once | The run refuses any change to the plan, code, models, packages or data files |
| 9. Release | Final report that follows the STROBE checklist for cross-sectional studies, a model description that follows the TRIPOD+AI checklist, and limits | A clean copy reproduces the report |

The simulation scripts in `scripts/` are tested only in part, about half of their lines, while the package in `src/` is held to 90%. Stages 3 and 4 move the prediction and formula code into the package, where that rule applies.

Stages 1 to 7 use the pilot and invented answers only. The plan is approved for that work, and stages 1 and 2 are finished. Stage 8 waits for a second approval.

## What the lock covers

The lock file is written once, on the day the plan is tagged, and every later run compares itself with it. It records the SHA-256 of the plan, the trained models and the survey files, the commit of the code, and the package versions. So far the loader checks the plan, the data manifest and the survey file it reads. It already requires the lock to list the models, code and packages, and stage 5 adds their checks.

| Event | What happens |
|---|---|
| The code has uncommitted changes, or differs from the tag | The run stops before the answers are read |
| The run finishes | The result is saved with the commit it came from, and a second run is refused |
| The run stops partway | The saved log shows how far it went, and the same code is started again |
| A code error is found after the answers open | The first result stays in the report beside the corrected one, and `docs/DEVIATIONS.md` explains the error |

The frustration answers open first, and the questions on hearing in noise and whispering open after the conclusions are saved. The later ones are described without a test.

## Figures in the report

Four figures carry the findings, and each answers one question. They are drawn with Matplotlib and saved as files that the report links to.

| Figure | Question it answers |
|---|---|
| Frustration by hearing level, with the 25 dB start marked | Does frustration rise where the score is still zero? |
| Gain over the score, split into people with a score of zero and everyone else | Who gains from a more detailed model? |
| Prediction error across 30 formulas, beside the change in people's scores | Do formulas that predict alike also score people alike? |
| How often the right formula is picked, beside the regret | When does good prediction reveal the right formula? |

A diagram of the data steps and a table of who was included accompany them. The third figure also gets an interactive version, where a reader chooses a starting level and an ear weight and sees whose score changes.

## If time runs short

Anything dropped is removed from the analysis plan before the tag, and everything still in the plan on that day is carried out. The first item in this order goes first.

1. The interactive figure
2. Results by age group and by difference between the ears
3. The comparison of starting levels
4. Scoring the 2017-2020 survey with the stored models
5. The pilot comparison of 30 formulas, which shrinks to the four main ones

The data checks, question 1 with its adjusted version, the single scoring of 2015-16 and the formula simulations all stay.

## Extensions after the core release

Each extension is separate, starts from the released results and is labeled exploratory. They are listed in the suggested order.

| Extension | What it adds | Skills shown | Finished when |
|---|---|---|---|
| A. Local data tables | Respondent, hearing and feature tables in Parquet, built and checked with DuckDB | Data engineering | An interrupted run resumes without repeated rows, and every count matches the core study |
| B. Richer measurements and a second model | Each tone in each ear, tones above 3 kHz, and a small boosted-tree model tuned inside the training groups | Machine learning | Every model uses the same people and groups, and the result is reported even if nothing improves |
| C. Wider simulations | All 30 formulas as the truth, more settings, and the survey size needed to tell formulas apart | Statistics | Every rate has an interval and a count of failed runs |
| D. Model package | Scoring a batch of people, a version for the model and its inputs, and a return to an earlier version | Machine learning engineering | Missing or reordered inputs are refused |
| E. Claim checker | Code that compares written claims with the results file, then a language model on the same test sentences | AI evaluation | Both are scored on sentences kept out of development, including the errors they approve |
| F. A second scoring rule | The same method on another published score | Research | The code runs on it with new settings alone |

Three of the ideas considered are left out because the data or the purpose of the study rules them out. Deep learning lacks the data, with 61 "always" answers in the pilot. A model for severe loss in one ear lacks the people, with 21 across two surveys. A public prediction service would invite use on real patients, which lies beyond what this study can justify.
