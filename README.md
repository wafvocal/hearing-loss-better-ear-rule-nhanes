# Does the 5:1 better-ear rule match the hearing difficulty people report?

The American Medical Association formula for hearing impairment counts the better ear five times as heavily as the worse one. This project uses public data from the US National Health and Nutrition Examination Survey (NHANES) to test whether that weight matches how often adults say their hearing leaves them frustrated in conversation.

The project is at the planning stage, with tested code in place and an analysis plan that is a draft awaiting approval. Data from 2011-12 has been explored. The frustration answers from 2015-16 and 2017-2020 stay closed until the plan is final and tagged `plan-v1.0`.

The main difficulty is telling two explanations apart. Frustration could exceed what the formula predicts because the worse ear deserves more weight, or because hearing loss starts to matter below the 25 dB where the formula begins counting. The plan uses a test that allows any starting level, and it fixes the conclusion for each possible result in advance.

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
