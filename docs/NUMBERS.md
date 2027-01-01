# Settings and figures

Each setting below has a source, so a reader can tell a published rule from a choice made for this project. "Chosen" means the plan fixes it by judgment, and the reason is given.

## Settings

| Setting | Value | Kind | Source or reason | Code |
|---|---|---|---|---|
| Frequencies averaged | 0.5, 1, 2, 3 kHz | Rule | AMA formula, in the federal claims manual | `hearing.AMA_TONES` |
| Starting level | 25 dB | Rule | Same | `hearing.impairment` |
| Points per dB | 1.5, up to 100 | Rule | Same | `hearing.SLOPE` |
| Worse-ear share | 1/6 | Rule | Five parts better ear, one part worse ear | `ear_weight.RULE_SHARE` |
| No response | 125 dB, or 115 dB in 2017-2020 | Chosen | 5 dB above the highest level each survey recorded | `surveys.Survey.no_response` |
| Wide ear gap | 50 dB at any used frequency | Chosen | Sound can cross to the other ear at large gaps, and the survey tested without masking | `hearing.wide_gap` |
| Age recorded for the oldest | 80 | Data | NHANES records everyone aged 80 or over as 80 | `surveys.OLDEST_AGE` |
| High tones held constant | 4, 6 and 8 kHz, in bands of 0-20, 20-40, 40-60 and 60-120 dB | Chosen | The formula leaves these tones out | `starting_level.HIGH_BANDS` |
| Small odds ratio | 1.25 per 10 dB | Chosen | Raises a 25% share to 29% | `starting_level.SMALL_ODDS_RATIO` |
| Bends in the score curve | 2.5, 10 and 30 points | Chosen | Spread over the range where most scores above zero fall | `ear_weight.SCORE_KNOTS` |
| Bands within each ear | 10-20, 20-30, 30-45 and 45-120 dB | Chosen | Narrower where more people are | `ear_weight.EAR_BANDS` |
| Large share to rule out | 0.35 | Chosen | About twice the formula's share | `ear_weight.LARGE_SHARE` |
| Main error rate | 2.5%, one-sided | Convention | Equals a two-sided 5% test | `ear_weight.ALPHA` |
| Error rate for survey differences | 5%, two-sided | Convention | | `ear_weight.DIFFERENCE_ALPHA` |
| Degrees of freedom | 17, 15 and 25 | Data | Sampling units minus strata in 2011-12, 2015-16 and 2017-2020; Welch-Satterthwaite when surveys are combined | `ordinal.Design` |
| Bends in the challenger model | 10, 20, 30 and 45 dB | Chosen | The same bands as the ear-weight test | `check_prediction_design.BANDS` |
| Groups for cross-validation | 5, of whole sampling units | Convention | Keeps people from one sampling unit on one side of each split | `check_prediction_design.FOLDS` |
| Formulas compared | 25 or 15 dB start, with a worse-ear share of 1/6 or 1/2 | Chosen | The rule, the start proposed in 1998 and 2013, and equal ears | `check_prediction_design.FORMULAS` |
| Spread between sampling units | 0.2 log odds | Assumed | Used only for invented answers | `simulate.UNIT_SPREAD` |
| First simulation seeds | 2027, 60000 and 80000 | Chosen | Any fixed value makes the runs repeatable | `scripts/` |

## Figures

Every figure quoted in the plan and reviews comes from one of these files. Each can be rebuilt with the command shown.

| File | Holds | Command |
|---|---|---|
| `results/pilot.json` | Pilot tests, allowed shares and the effect of leaving out one person | `uv run python scripts/reproduce_pilot.py` |
| `results/simulations.json` | How often each conclusion is reached when the truth is known | `uv run python scripts/run_simulations.py 1000` |
| `results/simulations_draft_0.2_table.json` | The same for the decision table in draft 0.2, kept as evidence for the change | Code as of commit `0b1260a`, with 300 runs |
| `results/simulations_draft_0.3_table.json` | The same for the decision table in draft 0.3 | Code as of commit `c6100e5`, with 1,000 runs |
| `results/starting_level.json` | Pilot and simulation results of the main test | `uv run python scripts/run_starting_level.py 1000` |
| `results/starting_level_first_check.json` | First check of a start below 25 dB, quoted in the second review | Code as of commit `c6100e5`, with 400 runs |
| `results/prediction_design.json` | Pilot trial and simulations of the prediction question and of telling formulas apart | `uv run python scripts/check_prediction_design.py 1000` |
| `docs/data_files.json` | Checksums and sources of the nine survey files | `uv run python scripts/download_data.py` |
