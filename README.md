# Does hearing frustration begin below 25 dB?

The American Medical Association formula for hearing impairment gives a score of zero to anyone whose ears both average 25 dB or better. This project uses public data from the US National Health and Nutrition Examination Survey (NHANES) to test whether frustration in conversation already rises with hearing loss among those adults. A second question, which gave the repository its name, is whether the formula is right to count the better ear five times as heavily as the worse one.

The 2011-12 pilot suggests that the formula misses something. Among adults who score zero, 22% of those with a worse ear at 10 dB or better are ever frustrated, compared with 38% of those between 20 and 25 dB. Tinnitus and hearing at higher tones may explain part of this link, so the main test is repeated with both held constant.

The project is at the planning stage, with tested code in place and an analysis plan that is a draft awaiting approval. The frustration answers from 2015-16 and 2017-2020 stay closed until the plan is final and tagged `plan-v1.0`. The plan fixes the conclusion for each possible result in advance, and simulations with invented answers show how often each conclusion would be right.

| Start here | Contents |
|---|---|
| [docs/ANALYSIS_PLAN.md](docs/ANALYSIS_PLAN.md) | Question, earlier studies, pilot results, tests, decision table and limits |
| [docs/reviews/](docs/reviews/) | What the plan review found and what changed |
| [docs/decisions.md](docs/decisions.md) | Choices in force, with reasons |
| [pilot/](pilot/) | Exploratory scripts behind the pilot and simulation figures |
| [docs/NUMBERS.md](docs/NUMBERS.md) | Every setting and figure, with its source |
| [src/ear_rule/](src/ear_rule/) | Tested code for the data, the survey model, the tests and the simulations |
| [results/](results/) | Pilot and simulation results behind the quoted figures |

These results are meant for research and learning, and they offer no medical advice or determination of disability or compensation.
