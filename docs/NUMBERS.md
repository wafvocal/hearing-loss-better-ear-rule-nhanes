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
| Bends in the score curve | 2.5, 10 and 30 points | Chosen | Spread over the range where most scores above zero fall | `ear_weight.SCORE_KNOTS` |
| Bands within each ear | 10-20, 20-30, 30-45 and 45-120 dB | Chosen | Narrower where more people are | `ear_weight.EAR_BANDS` |
| Large share to rule out | 0.35 | Chosen | About twice the formula's share | `ear_weight.LARGE_SHARE` |
| Main error rate | 2.5%, one-sided | Convention | Equals a two-sided 5% test | `ear_weight.ALPHA` |
| Error rate for survey differences | 5%, two-sided | Convention | | `ear_weight.DIFFERENCE_ALPHA` |
| Degrees of freedom | 17, 15 and 25 | Data | Sampling units minus strata in 2011-12, 2015-16 and 2017-2020 | `ordinal.Design` |
| Spread between sampling units | 0.2 log odds | Assumed | Used only for invented answers | `simulate.UNIT_SPREAD` |
| First simulation seeds | 2027 and 40000 | Chosen | Any fixed value makes the runs repeatable | `scripts/` |

## Figures

Every figure quoted in the plan and reviews comes from one of these files. Each can be rebuilt with the command shown.

| File | Holds | Command |
|---|---|---|
| `results/pilot.json` | Pilot tests, allowed shares and the effect of leaving out one person | `uv run python scripts/reproduce_pilot.py` |
| `results/simulations.json` | How often each conclusion is reached when the truth is known | `uv run python scripts/run_simulations.py 1000` |
| `results/simulations_draft_0.2_table.json` | The same for the decision table in draft 0.2, kept as evidence for the change | Code as of commit `0b1260a`, with 300 runs |
| `results/starting_level.json` | Evidence on where frustration begins | `uv run python scripts/check_starting_level.py` |
| `docs/data_files.json` | Checksums and sources of the nine survey files | `uv run python scripts/download_data.py` |
