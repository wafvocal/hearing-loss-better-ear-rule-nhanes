# Day 2 audit: data, statistics, writing and code

Work finished on 2 January 2027 was audited in four parts: the data steps and their SQL check, the statistics and error rates, the writing, and the code. Each finding was checked against the files before a change was made. The confirmation answers stayed closed throughout.

The sample counts held up, and no test in the plan changed. The largest gaps were in what the checks covered and in how the error rates were described.

## Data and the second count

| Finding | Evidence | Change |
|---|---|---|
| The SQL check covered group sizes and missed the values the models use | Nine errors planted in those values, such as swapped sex or shuffled weights, all passed | Both versions now total every model value, and ten planted errors are caught |
| The pilot questionnaire was read by the same function in both versions | 32 of the 80 figures compared depended on it | The SQL version reads the pilot files with its own reader |
| The description of the check overstated its independence | The later questionnaires still share a reader, and some figures repeat one count under two names | The guide states both limits |
| Three old pilot scripts loaded whole questionnaires, including closed answers | The third review had promised this fix for stage 1, and it was missed | The scripts read only the columns they use, and a test covers the rule |
| The rule for possible cross-hearing left open which reading it uses | First readings give 97, 112 and 82 people; final levels would give 118, 121 and 82 | The plan names the first readings, which the code already used |
| People with a record of failed readings were labeled as tested | 10, 26 and 26 people have only codes for levels that were not obtained | The step is now called "with a hearing record" |
| Run records left out the SQL file and the DuckDB version | The list of tracked code held Python files only | Both are recorded, with a checksum of the audited file |

## Statistics and error rates

| Finding | Evidence | Change |
|---|---|---|
| The plan gave the false alarm rate of the adjusted version only | The main test passes in 11% to 14% of runs when only tinnitus matters, and in 77% to 80% when high tones matter too | The plan reports both rates, and the conclusion for a link before adjustment no longer says that the formula misses frustration |
| No setting without any link existed, and the plan said most such runs are inconclusive | With no link at all, the main test passes in 2.5% of runs and 55% end as "small or absent" | The setting is added and the statement corrected |
| The opening figure of 75% had no point of comparison | A score unrelated to frustration would leave 87% of frustrated adults at zero | The comparison, intervals and a table of hits and misses are added |
| The benefit of a 15 dB start was shown without its cost | It finds 48% of frustrated adults in place of 25%, and specificity falls from 92% to 76% | Both are shown |
| Weighted and unweighted shares were mixed | 30% and 22% were unweighted; with weights they are 36% and 23% | All shares in the pilot section are weighted |
| Errors in the tinnitus answers were discussed and never simulated | With 20% of answers wrong and 5 dB of error in the high tones, the false alarm rate is 5%; with 8 dB of error alone it is 7% | Three settings are added |
| The error rate across several tests was unstated | The adjusted version and question 2 each keep 2.5% | The plan names one primary test and states that the combined rate can approach 5% |
| The 29% chance of a prediction claim was called the most realistic | Six settings are compatible with the pilot, and their chance of a claim runs from 2% to 74% | The plan gives the range and the intervals behind it |
| The cost of a wrong formula pick was averaged over the right picks as well | The average is 3 to 8 units over all runs, and 11 to 36 when the pick was not the best | Both are given |
| The chance that a formula pick is right was missing | A pick of 15 dB with equal ears would be right 54% of the time if the four formulas were equally likely | Added for all four |
| The false claim rate of question 2 assumed equal overall frustration in both surveys | With more frustration in 2015-16 and high tones at work, it is 6% | The setting is added |

## Code

Sixteen errors were planted in copies of the code after the fixes, one at a time. The tests catch fifteen, and the last one stops the simulation script with an error.

| Finding | Evidence | Change |
|---|---|---|
| The main rules of the lock had no test | Widening the pilot range and closing only one of the seven questions both passed every test | Each rule has its own test |
| A lock file with the plan alone opened every answer | Nothing checked that the models, code, packages and data were listed | The loader refuses an incomplete lock file |
| A lock kept in another folder opened the answers | The loader trusted whichever folder it was given, and one of the project's own tests relied on this | Survey files obey only the lock of their own project |
| The new test for careless file reads could be passed by a careless read | A whole-file read added to a pilot script went unnoticed | The test now inspects each call; file names built while a script runs remain beyond it |
| An absent package discarded a finished run | Versions were looked up after the work was done | They are collected at the start |
| Edits made during a run were missed | The code was compared with its commit at the start only | It is compared again at the end |
| A failed file swap left a mix of old and new results | The second of three swaps was made to fail | Earlier files are put back |
| Failed fits of the adjusted version were not reported | The stored simulations held 139 such failures in 28,000 survey runs, all at ages 70 and over and at most 2.2% in any setting | They are stored for each setting, and the plan states them. The conclusions already treated a failed fit as falling short, so no rate changed |
| The simulation scripts had no tests and no type checks | Coverage measured the package only | Tests cover how runs are counted, and the scripts pass strict type checks |

## Writing

The writing was checked for unexplained terms, claims stronger than their evidence, clipped openings, needless negatives and inconsistent names. Decibels, odds ratios, sampling units, cross-validation and regret are now explained where they first matter. The pilot result is described as exploratory. Text that described finished or dropped work as current was corrected.

## Left open

| Point | Reason |
|---|---|
| The full lock, which compares models, code, packages and data | Stage 5 of the build plan |
| Each survey is read several times while the sample is counted | It costs seconds and changes no result |
| Codes for noise, whispering and general hearing have no list of allowed values | They will be added before the plan is tagged |
