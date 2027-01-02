# Settings and figures

Each setting below has a source, so a reader can tell a published rule from a choice made for this project. Five kinds appear in the table. A rule comes from the AMA formula, data come from the survey files, and a convention is common statistical practice. An assumption is made for the simulations, and a chosen setting is one the plan fixes by judgment, with its reason given.

## Settings

| Setting | Value | Kind | Source or reason | Code |
|---|---|---|---|---|
| Frequencies averaged | 0.5, 1, 2, 3 kHz | Rule | AMA formula, in the federal claims manual | `hearing.AMA_TONES` |
| Starting level | 25 dB | Rule | Same | `hearing.impairment` |
| Points per dB | 1.5, up to 100 | Rule | Same | `hearing.SLOPE` |
| Worse-ear share | 1/6 | Rule | Five parts better ear, one part worse ear | `ear_weight.RULE_SHARE` |
| No response | 100 to 125 dB, set for each tone in each survey | Chosen | 5 dB above the loudest level recorded at that tone in that survey | `surveys.PILOT` |
| Race and Hispanic origin | Six groups, with non-Hispanic White as the reference | Chosen | The groups NHANES publishes, and the largest one as the reference | `surveys.RACE_GROUPS` |
| Education | Up to high school, some college, college graduate | Chosen | Three groups keep enough people in each among older adults | `surveys.confounders` |
| Depression | PHQ-9 score from 0 to 27, when all nine items are answered | Convention | The published way to score the questionnaire | `checks.DEPRESSION_ITEMS` |
| Wide ear gap | 50 dB at any used frequency, on the first readings | Chosen | Sound can cross to the other ear at large gaps, and the survey tested without masking. The first readings decide who is sent for a retest, so the gap uses the same ones | `hearing.wide_gap` |
| Age recorded for the oldest | 80 | Data | NHANES records everyone aged 80 or over as 80 | `surveys.OLDEST_AGE` |
| High tones held constant | 4, 6 and 8 kHz, in bands of 0-20, 20-40, 40-60 and 60-120 dB | Chosen | The formula leaves these tones out | `starting_level.HIGH_BANDS` |
| Small odds ratio | 1.25 per 10 dB | Chosen | Raises a 25% share to 29% | `starting_level.SMALL_ODDS_RATIO` |
| Bends in the score curve | 2.5, 10 and 30 points | Chosen | Spread over the range where most scores above zero fall | `ear_weight.SCORE_KNOTS` |
| Bands within each ear | 10-20, 20-30, 30-45 and 45-120 dB | Chosen | Narrower where more people are | `ear_weight.EAR_BANDS` |
| Large share to rule out | 0.35 | Chosen | About twice the formula's share. Used by the earlier ear-weight test, which is now a description | `ear_weight.LARGE_SHARE` |
| Main error rate | 2.5%, one-sided | Convention | Equals a two-sided 5% test | `ear_weight.ALPHA` |
| Error rate for survey differences | 5%, two-sided | Convention | Used by the earlier ear-weight test | `ear_weight.DIFFERENCE_ALPHA` |
| Degrees of freedom | 17, 15 and 25 | Data | Sampling units minus strata in 2011-12, 2015-16 and 2017-2020; Welch-Satterthwaite for a difference between two surveys | `ordinal.Design` |
| Bends in the challenger model | 10, 20, 30 and 45 dB | Chosen | The same bands as the flexible ear-weight model | `prediction.BANDS` |
| Groups for cross-validation | 5, of whole sampling units | Convention | Keeps people from one sampling unit on one side of each split | `prediction.FOLDS` |
| Formulas compared | 25 or 15 dB start, with a worse-ear share of 1/6 or 1/2 | Chosen | The rule, the start proposed in 1998 and 2013, and equal ears | `prediction.FORMULAS` |
| Formulas compared on the pilot | Starts of 10, 15, 20, 25 and 30 dB with worse-ear shares of 0.10, 1/6, 0.20, 0.25, 0.35 and 0.50 | Chosen | Covers the published proposals and values on either side | `formulas.GRID` |
| Large change in a score | 5 points | Chosen | More than twice the change that a 5 dB step in one tone of one ear can make | `formulas.LARGE_CHANGE` |
| Ways to form the groups | 20, with stored seeds | Chosen | Shows how much the pilot gains depend on the grouping | `check_prediction_design.pilot_trial` |
| Setting that matches the pilot | The score's own curve and a straight rise from 10 to 25 dB, with ears at 5:1, tinnitus and high tones | Chosen | Invented pilots from this setting resemble the real one on both questions | `check_prediction_design.AS_IN_PILOT` |
| Half the effect | Every hearing effect of that setting multiplied by 0.5 | Chosen | The pilot suggested the question, so its effect may be too large | `simulate.World.strength` |
| Shift in overall frustration | 0.4 log odds up or down | Assumed | Checks whether a change between surveys alters the prediction test | `check_prediction_design.WORLDS` |
| Random error in high tones | 5 or 8 dB in each ear's average | Assumed | Checks how far measurement error weakens the adjusted version | `run_starting_level.SETTINGS` |
| Wrong tinnitus answers | 20%, chosen at random | Assumed | Checks the same for the tinnitus question | `run_starting_level.SETTINGS` |
| Spread between sampling units | 0.2 log odds | Assumed | Used only for invented answers | `simulate.UNIT_SPREAD` |
| Weights for people left out | A logistic model on background and the general hearing rating | Chosen | Several of these differ between adults with and without a complete test | `balance.completeness_weights` |
| Grouping for the refitted cutoffs | One, with the seed 80000, over units sorted by stratum and number | Chosen | Named in advance, so no other can be picked after the result is seen | `question_two.FOLD_SEED` |
| Groups in the calibration check | 5, of about equal survey weight | Convention | Fine enough to show a trend, with enough people in each | `prediction.GROUPS` |
| First simulation seeds | 2027, 60000, 70000, 75000, 80000 and 90000 | Chosen | Any fixed value makes the runs repeatable | `scripts/` |

## Figures

The figures quoted in the plan come from these files, and each can be rebuilt with the command shown. One exception is the note that the two 1 kHz readings differ by more than 10 dB for one ear, which was counted once from the hearing files. A few figures in the reviews describe checks that were run once, and those say so.

| File | Holds | Command |
|---|---|---|
| `results/pilot.json` | Pilot tests, allowed shares and the effect of leaving out one person | `uv run python scripts/reproduce_pilot.py` |
| `results/simulations.json` | How often each conclusion is reached when the truth is known | `uv run python scripts/run_simulations.py 1000` |
| `results/simulations_draft_0.2_table.json` | The same for the decision table in draft 0.2, kept as evidence for the change | Code as of commit `0b1260a`, with 300 runs |
| `results/simulations_draft_0.3_table.json` | The same for the decision table in draft 0.3 | Code as of commit `c6100e5`, with 1,000 runs |
| `results/starting_level.json` | Pilot and simulation results of the main test, and how well a score above zero marks frustrated adults | `uv run python scripts/run_starting_level.py 1000` |
| `results/starting_level_first_check.json` | First check of a start below 25 dB, quoted in the second review | Code as of commit `c6100e5`, with 400 runs |
| `results/prediction_design.json` | Pilot trial, simulations of the prediction question, and invented pilots beside the real one | `uv run python scripts/check_prediction_design.py 1000` |
| `results/formula_grid.json` | 30 formulas on the pilot: prediction error, and how many scores each one changes | `uv run python scripts/compare_formulas.py` |
| `results/formula_recovery.json` | How often picking the best predictor finds the true formula, and the regret | `uv run python scripts/check_formula_recovery.py 1000` |
| `results/error_rates.json` | How often each version of the main test passes when there is no link | `uv run python scripts/check_error_rates.py 2000` |
| `results/leakage_and_balance.json` | Checks for leakage, rare answers, differences between surveys and people left out | `uv run python scripts/check_leakage_and_balance.py` |
| `results/models.json` | The prediction models trained on the pilot, which the later surveys are scored with | `uv run python scripts/train_models.py` |
| `results/models_hearing_alone.json` | The same models without sex and age | Written by `train_models.py` |
| `results/refit_folds.json` | The group of every sampling unit in which the cutoffs are refitted | Written by `train_models.py` |
| `results/pilot_calibration.json` | Predicted beside reported shares for pilot people the models never saw | Written by `train_models.py` |
| `results/sample_counts.json` | Counts of people at each step in all three surveys, totals of every model value, and weighted pilot shares | `uv run python scripts/count_sample.py` |
| `results/sample_steps.md` | The counts at each step as a table | Written by `count_sample.py` |
| `results/count_audit.json` | How many of those figures a second version in SQL agrees with | `uv run python scripts/audit_counts.py` |
| `results/prediction_design_draft_0.5.json` | The simulations quoted in draft 0.5, kept as evidence for the change | Code as of commit `8160dc3`, with 1,000 runs |
| `results/runs/` | A record of each stored run, with its code version, settings, counts and checksums | Written with the results |
| `docs/data_files.json` | Checksums and sources of the twelve survey files | `uv run python scripts/download_data.py` |
