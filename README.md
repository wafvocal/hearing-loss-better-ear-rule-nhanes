# What does the AMA hearing score miss about frustration?

The American Medical Association (AMA) formula for hearing impairment gives a score of zero to anyone whose ears both average 25 decibels (dB) or better. A hearing level in dB is the softest sound a person can hear, so a lower number means better hearing. This project uses public data from the National Health and Nutrition Examination Survey (NHANES) to measure what the score leaves out.

In the 2011-12 survey, an estimated 87% of US adults aged 20 to 69 score zero, and that group holds 75% of the adults who are ever frustrated in conversation because of their hearing. If the score carried no information about frustration, the group would hold 87% of them. The score does carry some, and it still gives a zero to three in four frustrated adults.

| Question | Method |
|---|---|
| Does frustration rise with hearing loss among adults who score zero? | Survey-weighted ordinal regression, with the conclusion for each result fixed in advance |
| How much better does a model that keeps both ears' hearing levels predict frustration? | Models trained on one survey and scored once on a later one |
| Can surveys like these tell one scoring formula from another? | Simulations in which the true formula is known |

The 2011-12 pilot suggests that the formula misses part of the frustration people report. Among adults who score zero, 22% of those with a worse ear at 10 dB or better are ever frustrated, compared with 38% of those between 20 and 25 dB. Age, tinnitus and hearing at higher tones may explain part of this link, so the main test holds age constant and is repeated with the other two held constant.

The repository is named after the rule that counts the better ear five times as heavily as the worse one. In simulations, surveys of this size often failed to tell that weight from a heavier one for the worse ear, so the study reports the range of weights the data allow.

The analysis plan is approved for the work on the pilot, and two of its nine build stages are finished. The first covers data checks and run records, and the second counts the sample again in SQL. The data loader refuses to read the frustration answers from 2015-16 and 2017-2020 until the code is reviewed, the full run is rehearsed and the plan is tagged `plan-v1.0`.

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
