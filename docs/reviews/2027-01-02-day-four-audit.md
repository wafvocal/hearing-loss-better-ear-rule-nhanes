# Audit of the prediction and formula stages

January 2, 2027, after stages 3 and 4 of the build plan. Two automated audits, run separately, read the new code with its statistics and the new writing. Each finding was checked against the files before anything changed. No figure stored so far was wrong, and no closed answer was read.

## Code and statistics

| Finding | Evidence | Change |
|---|---|---|
| The seed in the plan did not fix the grouping used to refit the cutoffs | With the same seed, 9 of the 30 sampling units stayed in their fold when only the analysis group was loaded, and 6 when the rows were shuffled | The units are sorted by their own numbers first, and the grouping is stored in a file |
| Many errors would have gone unnoticed | 16 of 22 planted errors passed every test | New tests; all 18 errors planted afterwards are caught |
| The second decision table existed in words alone | No code returned its rows, and the models with hearing alone were missing | Code scores a later survey, returns the conclusion and every planned check, and the missing models are stored |
| The plan left open which cutoffs the other results use | Someone could have chosen after seeing the answers | Refitted ones for every result, with the models as trained beside them |
| The chance of a false claim was given as 2.5% without a condition | A link caused by tinnitus and high tones alone is reported as remaining in 2% to 8% of simulated runs | Called nominal, with that range beside it |
| The weights for people without a complete test were called unaffected by depression | Adding the depression score moves the pilot odds ratio from 1.61 to 1.53, and the adjusted one from 1.26 to 1.18 | Reported as a labeled check for every survey |
| The pilot's own pick was described with the rates of another method | The pilot picks by cross-validation, whose pick of 15 dB with equal ears has the right ear weight 29% of the time | Both rates are given, with the starting chance |
| Shares had simple intervals, although the plan names Korn-Graubard ones | A group where nobody said "always" had an interval of 0 to 0 | Korn-Graubard intervals with the NCHS reliability rules |
| Refitting could fail without a word | With nobody answering "always", it returned a cutoff of 53 | It stops with an error |

## Writing

The audit compared more than 80 figures in the text with the stored results, and the plan matched wherever a stored value exists. Two rows of the decision log and three changelog lines held old figures. Statements that claimed more than one exploratory sample can show were softened, such as calling two formulas equally good predictors, and four terms joined the glossary.
