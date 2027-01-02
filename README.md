# What does the AMA hearing score miss about frustration?

This study of US survey data fixes its analysis before the answers it tests are opened. It asks whether adults whom a widely used hearing formula scores as unimpaired still report more frustration as their hearing worsens. It is a data science student's portfolio project, and it applies survey statistics, prediction and simulation, with tested Python, a second count in SQL and a check against R.

Hearing is measured in decibels hearing level (dB): the softest tone a person hears, compared with young adults with normal hearing, who average 0 dB. Higher numbers mean worse hearing. The American Medical Association (AMA) formula gives an impairment score of zero to anyone whose ears both average 25 dB or less. This project uses public data from the National Health and Nutrition Examination Survey (NHANES) to measure what that score leaves out.

In the 2011-12 survey, an estimated 87% of US adults aged 20 to 69 with both ears tested score zero. That group holds 75% of the adults who are ever frustrated in conversation because of their hearing. If the score carried no information about frustration, the group would hold 87% of them. The score does carry some, and it still gives a zero to three in four frustrated adults.

| Question | Method |
|---|---|
| Does frustration rise with hearing loss among adults who score zero? | Survey-weighted regression for ordered answers (never to always), with the conclusion for each result fixed in advance |
| How much better does a model that keeps both ears' hearing levels predict frustration? | Models trained on one survey and scored once on a later one |
| Can surveys like these tell one scoring formula from another? | Simulations in which the true formula is known |

In the 2011-12 pilot, frustration rises with hearing level among adults who score zero. Of those whose worse ear averages 10 dB or less, 22% are ever frustrated, compared with 38% of those between 20 and 25 dB. Age, tinnitus and hearing at higher tones may explain part of this link. The main test therefore holds age constant and is repeated with the other two held constant, and a third version also holds noise exposure, race and Hispanic origin, education and interview language constant. With tinnitus and high tones held constant, the pilot link falls just short of the plan's threshold, and the pilot prompted the question, so only the later surveys can test it.

The repository is named after the rule that counts the better ear five times as heavily as the worse one. In simulations, surveys of this size often failed to tell that weight from a heavier one for the worse ear, so the study reports the range of weights the data allow.

The analysis plan is approved for the work on the pilot, and four of its nine build stages are finished. The first covers data checks and run records, and the second counts the sample again in SQL. The third trains and stores the prediction models, and the fourth tests whether surveys can tell scoring formulas apart. On the pilot, no formula among 30 gains more than about 1% of the score's prediction error.

The data loader refuses to read the frustration answers from 2015-16 and 2017-2020 for now. It opens them only after the code review, a rehearsal of the full run and the git tag `plan-v1.0`.

## Running it

Running the project needs Python 3.12 and [uv](https://docs.astral.sh/uv/). The first command installs the locked packages, the second downloads the twelve NHANES files and checks their checksums, and the third runs the tests.

```powershell
uv sync --locked
```

```powershell
uv run python scripts/download_data.py
```

```powershell
uv run pytest
```

[docs/NUMBERS.md](docs/NUMBERS.md) lists the script behind every quoted figure. No license has been chosen yet, so reuse of the code or text needs the author's permission.

| Start here | Contents |
|---|---|
| [docs/ANALYSIS_PLAN.md](docs/ANALYSIS_PLAN.md) | Questions, pilot results, tests, decision tables and limits |
| [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md) | Work stages, what the lock covers, and extensions |
| [results/sample_steps.md](results/sample_steps.md) | How many people each step keeps, in all three surveys |
| [docs/EARLIER_STUDIES.md](docs/EARLIER_STUDIES.md) | What others have found, with samples |
| [docs/reviews/](docs/reviews/) | What each plan review found and what changed |
| [docs/decisions.md](docs/decisions.md) | Choices in force, with reasons |
| [docs/NUMBERS.md](docs/NUMBERS.md) | Every setting and figure, with its source |
| [src/ear_rule/](src/ear_rule/) | Tested code for the data, the survey model, the tests and the simulations |
| [sql/count_audit.sql](sql/count_audit.sql) | The sample and every model value counted a second time in SQL |
| [scripts/](scripts/) and [results/](results/) | Commands that produce the quoted figures, and their output |
| [by_hand/](by_hand/) | Second versions of the error measure and the join, which must agree with the package |
| [pilot/](pilot/) | The first exploratory scripts |

These results are meant for research and learning, and they offer no medical advice or determination of disability or compensation.
