# Second review: earlier findings checked again, and new ones

The tests in the plan now exist as tested code, which made it possible to check each earlier finding against a working version. This review was done on 2 January 2027 while the confirmation answers stayed closed.

The main result is a flaw in the plan itself, because the decision table in draft 0.2 could reach a confident wrong conclusion, and the corrected table will often end as inconclusive. The pilot also points to a related question that the data can answer much better.

## Earlier findings, checked again

| Finding from the first review | Status | Evidence |
|---|---|---|
| A curved effect makes the test reject a true 5:1 rule | Fixed | The flexible test reached a false "counts for more" in 0.4% to 2.4% of runs across 11 settings where 5:1 is true |
| The worse-ear share is unstable | Open, limited by the data | The pilot allows shares from 0.18 to 0.99 in the score test and 0.08 to 0.99 in the flexible test |
| Pilot intervals were too narrow | Fixed | The new variance agrees with a jackknife and with the R `survey` package |
| Power was overstated | Worse than recorded | The 93% and 44% in draft 0.2 covered the score test alone. The chance of concluding that the worse ear counts for more, at a true share of 0.50, is 12% to 23% |
| Conclusions were undefined for most outcomes | Fixed after a second error | Two rows of the draft 0.2 table could mislead, as described below |
| The frustration question sits in different places | Open, built into the surveys | Surveys are fitted separately and compared first |
| The whisper question is a weak control | Fixed | It is a description only |
| Frustration differs from impairment | Open, built into the question | Claims stay limited to frustration |
| Ear disease may explain part of the result | Partly fixed | Tinnitus is in the table; ear infections were asked about in 2015-16 only |
| Some required retests are missing | Fixed in code | Leaving out these people and those with wide ear gaps moves the pilot statistic from 2.20 to 4.25 |
| Hearing averages are missing for some adults | Open | The reweighted analysis still needs code; in 2015-16, excluded adults were more often device users (6.6% beside 2.3%) |
| One value stood for "no response" in every survey | Fixed | The correct value changes one count in the plan from 83 to 82 |
| Device questions differ | Open, built into the surveys | Each definition is coded and stated |
| The data lock matched file names | Fixed | The loader reads only the requested columns and refuses closed ones |
| Ear weight and starting level are tangled together | Worse than recorded | This is the cause of the table error below |

## New findings: details

| Finding | Evidence | Action |
|---|---|---|
| The pilot's shape check used a different model from the plan | The script stacked the four cutoffs of the scale; the ordinal model gives 1.12 where the plan reported 2.07 | Plan corrected |
| Unknown answers were counted as "no" | Nine answers on tinnitus or devices across the three surveys | Fixed |
| Everyone aged 80 or over is recorded as 80 | 467 of 1,287 adults in 2017-2020 | Given their own term |
| One person can move the pilot across its threshold | Leaving out one person gives values from 1.79 to 2.64, where 2.11 is needed | The report will show this range for the confirmation data |
| The effect differs along the frustration scale | The flexible test gives 0.01, 1.97, 2.40 and 1.25 at the four cutoffs, while the model assumes one effect | Each cutoff is reported |
| Someone else answered for a few people | 5, 6 and 32 people in the three surveys, or 2.5% of the older group | A check without them is added to the plan |
| Some planned steps have no code yet | Exclusion weights, the two secondary tests, the whisper comparison and the cross-validation | Needed before the answers are opened |
| Three old pilot scripts read whole questionnaire files | They use only the device question | Replaced by the package; the scripts stay as a record |

## New findings: the design

The most serious finding is that two rows of the draft 0.2 table relied on a test that assumes impairment starts at 25 dB. The pilot fits better when frustration starts lower. A curve that starts at 10 dB has a deviance of 8,988 with the ears at 5:1, beside 9,035 for the AMA score curve, which has as many terms.

In simulated surveys with that lower start, the draft 0.2 table gave these wrong answers in 300 runs per setting.

| Truth | Wrong conclusion | How often |
|---|---|---|
| 5:1 is correct | The worse ear counts for less | 28% |
| 5:1 is correct, and tinnitus adds frustration | The worse ear counts for less | 22% |
| The worse-ear share is 0.35 | Consistent with 5:1, and 0.35 is unlikely | 62% |
| The worse-ear share is 0.50 | Consistent with 5:1, and 0.35 is unlikely | 24% |

The corrected table lets the flexible test decide every conclusion about the weight. In 1,000 runs per setting, each wrong firm conclusion now appears in at most 6% of runs. The cost is that the study ends as inconclusive in 16% to 84% of runs, depending on the truth.

Some design limits remain after this correction. Two surveys that share the same truth are declared different in 5% to 13% of runs, which ends the analysis early. The simulations give adults aged 70 and over the effect seen at ages 20 to 69, so the figures for that group are guesses. Survey weights also matter: the pilot statistic is 2.20 with them and 2.94 when everyone counts equally.

## New findings: the question

More NHANES data will leave the ear-weight question where it is. The frustration question appears in the 2011-12, 2015-16 and 2017-2020 surveys only, and all three are already in use. The question is also narrow, rests on one survey item, and was answered in favor of 5:1 by a clinical study of 1,001 people.

The same data can say much more about where frustration begins. The formula counts nothing below 25 dB, and the pilot shows an effect there.

| Pilot evidence, ages 20 to 69 | Result |
|---|---|
| Extra effect between 10 and 25 dB | 5.52, where 2.11 is needed |
| After adjusting for tinnitus | 4.90 |
| After adjusting for hearing at 4 to 8 kHz, which the formula leaves out | 2.65 |
| Adults with an AMA score of zero who are ever frustrated | 25% |
| Share of all frustrated adults whose AMA score is zero | 75% |

With simulated answers, the two confirmation surveys detect an effect that starts at 10 to 15 dB in 67% to 100% of runs. They report one wrongly in 3% to 6% of runs when the effect starts at 25 dB or higher.

Earlier studies have covered part of this question. [Spankovich 2018](https://doi.org/10.1016/j.heares.2017.12.001) found hearing difficulty in 15% of US adults with normal averages in NHANES 1999-2002, and [a 2022 study](https://doi.org/10.1097/mao.0000000000003683) reported general trouble hearing below 25 dB in surveys up to 2015-16. Both used a general hearing question and averages that include 4 kHz. A quick search found neither frustration nor the AMA score examined this way, and a full search is needed before claiming that.

## What should happen next

Making the starting level the main question and the ear weight the second would give the study a question it can answer. The change has to be made before the confirmation answers are opened, and it needs a new draft of the plan and a full literature search.
