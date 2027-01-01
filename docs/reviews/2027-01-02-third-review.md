# Third review: draft 0.5 checked from four sides

Draft 0.5 was reviewed on 2 January 2027 for its statistics, its use of hearing science, its code and schedule, and the match between every quoted figure and its source. The confirmation answers stayed closed throughout. Each main claim of the reviews was checked against the data, the code or the cited abstract before a change was made.

The design held up, and no new test was needed. Three statements in draft 0.5 were wrong or too optimistic, two decision tables could be read in two ways, and the lock on the answers covered too little. All 230 table figures matched their files.

## Errors in draft 0.5

| Finding | Evidence | Change in draft 0.6 |
|---|---|---|
| The claim that prediction favors equal ears when the truth is 5:1 came from how the simulation was built | Those settings also let high tones raise frustration, mostly through the worse ear. With ears truly at 5:1, equal ears were picked in 57% of runs with high tones and 18% without | Settings are shown with and without high tones, and the plan names high-tone loss as the reason |
| The chance of a claim on question 2 was overstated | The simulation retrained the models on an invented pilot in every run, while the real models are already fixed by the pilot. The 70% setting matched the pilot on question 1 only | Stored models are scored, and a new setting matches the pilot on four figures. The chance of a claim is now 29%, where draft 0.5 gave 43% |
| "Half the pilot's effect" was 72% of it | The adjusted odds ratio of 1.18 is that share of 1.27 on the log scale | The new setting is halved directly |
| The opening left out how well the score separates people | Ever frustrated: 58% of adults with a score above zero, 25% of those at zero | Added to the opening |
| One purpose of the formula was missing | The 1979 formula was published to estimate hearing handicap | Opening rewritten |
| Two earlier studies were described loosely | Phaneuf 1985 found an even chance of judged disability at 25 dB and argued for a lower cutoff than some groups. The worse-ear advantage in Okamoto 2005 lost significance after people with noise exposure, tinnitus or ear disease were left out | Both reworded |

## Gaps in the design

| Finding | Change in draft 0.6 |
|---|---|
| "Above zero" could mean the estimate or its whole interval | Every row now refers to the whole interval |
| "Question 1 passes" left open which version and survey | It is the main test in 2015-16 |
| A score that looked better than the challenger could be over-read, because trained models lose some accuracy on new people | That result now speaks about the trained model only |
| The adjusted version was said to decide the cause | The plan now says whether the link remains after adjustment |
| The false-alarm rates assume that tinnitus and high tones are measured without error | Stated in the plan, with a new setting: 5 dB of random error in the high tones raises the rate from 3% to 6% |
| The share the score keeps had no interval | Fieller's method, shown only when the challenger clearly improves on sex and age |
| The split by score could seem to explain a gain | Each part has an interval and no conclusion |
| Small choices were still open, such as age groups, calibration and ties | Listed in one table in the plan |
| The regret was defined in words only | Defined as the expected error above that of the best candidate, and now computed |
| The chance of a claim depends on overall frustration staying the same between surveys | Two settings shift it by 0.4 log odds |
| A failed study had no stated finding | The headline would be the range of effects the data rule out |

## Code and schedule

| Finding | Change |
|---|---|
| The lock covered the plan alone | It will also cover models, code, packages and data files, and a second run will be refused |
| Independent code review came after the answers open | Review and a full rehearsal now come before the tag |
| The prediction script counted a missing answer as "never" | It now stops with an error. No quoted figure was affected, because invented and pilot answers were complete |
| A stratum with one sampling unit was dropped without notice | It now stops with an error |
| Twelve quoted counts had no stored source | They are in `results/sample_counts.json` |
| Parts of the plan could be dropped after the answers open | Anything dropped leaves the plan before the tag |
| Old pilot scripts read whole questionnaire files | Stage 1 removes that access and adds a test for it |
| The core study showed no SQL | A second count of the sample in SQL is added |

## Scope

The ear-weight test is now a description, which was the largest change. It ended inconclusive in most simulated settings, no result of it would change questions 1 and 2, and it added a second decision table and a third hypothesis. The study still reports which weights the data allow.

Two further suggestions stay out of the core study. A boosted-tree model stays among the extensions, because the core needs to be finished and explained first. A model trained only on people with a score of zero was left out, because question 1 already tests that group directly.

The pilot trial also gained a model that keeps the 25 dB start and lets the worse ear take any weight. It shows whether the weight or the start costs the score more.

## What stays open

| Limit | Why it stays |
|---|---|
| Frustration is a single question with unknown repeatability | NHANES asked it once |
| Two papers report frustration answers from the confirmation surveys | They stay unread until the answers open |
| The pilot suggested question 1, so its effect may be too large | Simulations at half the effect are shown |
| Random error in high-tone hearing | The data hold no repeat measurement of those tones for most people |
